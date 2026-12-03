"""Read only, no model call: which stored chunks the vector index never returns.

Uses the stored vectors of a few chunks as query vectors, with a limit of all objects, and
reports per source the chunks no search returned.

    uv run python unreachable_chunks.py <collection> [<collection> ...]
"""

import sys
from collections import Counter

import weaviate

from rag_advanced.db.collection_definition import CHUNK_COLLECTION_DEFINITION

vector_name = CHUNK_COLLECTION_DEFINITION.vectors[0].name
client = weaviate.connect_to_local()
try:
    for collection_name in sys.argv[1:]:
        collection = client.collections.get(collection_name)
        stored = {}
        sources = {}
        for item in collection.iterator(include_vector=True, return_properties=["source"]):
            stored[item.uuid] = item.vector[vector_name]
            sources[item.uuid] = item.properties["source"]
        reached = set()
        probes = list(stored)[:: max(1, len(stored) // 5)][:5]
        for probe in probes:
            result = collection.query.near_vector(
                near_vector=stored[probe], target_vector=vector_name, limit=len(stored), return_properties=[]
            )
            reached.update(item.uuid for item in result.objects)
        missing = [uuid for uuid in stored if uuid not in reached]
        print(f"== {collection_name}: {len(stored)} stored, {len(reached)} reached by {len(probes)} searches, {len(missing)} never")
        for source, count in Counter(sources[uuid] for uuid in missing).most_common():
            total = sum(1 for value in sources.values() if value == source)
            print(f"    {count} of {total} chunks: {source}")
finally:
    client.close()
