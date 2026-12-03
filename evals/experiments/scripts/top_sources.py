"""Read only: which files fill the first N chunks of a plain vector search, with the access filter only.

    uv run python top_sources.py <repository folder> <collection>,<collection> <access level> <N> <question>
"""

import sys
import tomllib
from collections import Counter
from pathlib import Path

import weaviate
from openai import OpenAI
from weaviate.classes.query import Filter, MetadataQuery

from rag_advanced.db.collection_definition import CHUNK_COLLECTION_DEFINITION
from rag_advanced.settings import load_secrets

base_dir = Path(sys.argv[1])
collection_names = sys.argv[2].split(",")
access_level = sys.argv[3]
depth = int(sys.argv[4])
question = sys.argv[5]
settings = tomllib.loads((base_dir / "settings.toml").read_text())
vector_name = CHUNK_COLLECTION_DEFINITION.vectors[0].name

load_secrets(base_dir)
vector = OpenAI().embeddings.create(model=settings["embedding"]["model"], input=[question]).data[0].embedding
client = weaviate.connect_to_local()
try:
    for collection_name in collection_names:
        result = client.collections.get(collection_name).query.near_vector(
            near_vector=vector,
            target_vector=vector_name,
            limit=depth,
            filters=Filter.by_property("audience").contains_any(settings["access"][access_level]),
            return_properties=["source"],
            return_metadata=MetadataQuery(distance=True),
        )
        counter = Counter(item.properties["source"] for item in result.objects)
        last = 1 - result.objects[-1].metadata.distance
        first = 1 - result.objects[0].metadata.distance
        print(f"== {collection_name}: first {depth} chunks, cosine {first:.3f} to {last:.3f}")
        for source, count in counter.most_common():
            print(f"    {count:2d} x {source}")
finally:
    client.close()
