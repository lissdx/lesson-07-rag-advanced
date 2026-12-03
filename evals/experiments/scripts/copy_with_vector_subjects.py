"""Copy every chunk of a source collection into an empty target collection, with subjects chosen by vector.

No embedding call: a document's vector is the mean of its stored chunk vectors; its subjects come from a
near_vector search over NovaOpsSubject: every subject within DELTA of the document's best one, at least MINIMUM.
Every chunk of the document gets those subjects; text, other properties, UUID and vector are copied unchanged.
Reads the source only. Stops when the target is not empty.

    uv run python copy_with_vector_subjects.py <source collection> <target collection>
"""

import math
import sys
from collections import defaultdict

import weaviate
from weaviate.classes.data import DataObject
from weaviate.classes.query import MetadataQuery

from rag_advanced.db.collection_definition import CHUNK_COLLECTION_DEFINITION

SUBJECT_COLLECTION = "NovaOpsSubject"
SUBJECT_VECTOR = "subject"
DELTA = 0.04
MINIMUM = 3

source_name, target_name = sys.argv[1], sys.argv[2]
vector_name = CHUNK_COLLECTION_DEFINITION.vectors[0].name


def normalized(vector):
    length = math.sqrt(sum(x * x for x in vector))
    return [x / length for x in vector]


client = weaviate.connect_to_local()
try:
    target = client.collections.get(target_name)
    if target.aggregate.over_all(total_count=True).total_count:
        print(f"{target_name} is not empty; nothing changed")
        sys.exit(1)

    chunks = list(client.collections.get(source_name).iterator(include_vector=True))
    by_source = defaultdict(list)
    for chunk in chunks:
        by_source[chunk.properties["source"]].append(chunk)

    subject_collection = client.collections.get(SUBJECT_COLLECTION)
    subjects_of = {}
    for source, items in sorted(by_source.items()):
        total = [0.0] * len(items[0].vector[vector_name])
        for item in items:
            total = [a + b for a, b in zip(total, normalized(item.vector[vector_name]))]
        result = subject_collection.query.near_vector(
            near_vector=normalized(total),
            target_vector=SUBJECT_VECTOR,
            limit=9,
            return_properties=["name"],
            return_metadata=MetadataQuery(distance=True),
        )
        scored = [(1 - item.metadata.distance, item.properties["name"]) for item in result.objects]
        best = scored[0][0]
        chosen = [name for score, name in scored if score >= best - DELTA]
        if len(chosen) < MINIMUM:
            chosen = [name for _, name in scored[:MINIMUM]]
        subjects_of[source] = chosen
        print(f"{source:58} {len(items):2d} chunks | " + ", ".join(f"{name} {score:.2f}" for score, name in scored if name in chosen))

    objects = [
        DataObject(
            properties={**chunk.properties, "subjects": subjects_of[chunk.properties["source"]]},
            uuid=chunk.uuid,
            vector={vector_name: chunk.vector[vector_name]},
        )
        for chunk in chunks
    ]
    result = target.data.insert_many(objects)
    if result.has_errors:
        print(f"insert errors: {len(result.errors)}; first: {next(iter(result.errors.values()))}")
        sys.exit(1)
    count = target.aggregate.over_all(total_count=True).total_count
    print(f"\ncopied {count} of {len(chunks)} chunks of {len(by_source)} documents into {target_name}")
finally:
    client.close()
