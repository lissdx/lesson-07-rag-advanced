"""Read only: does the vector index return every chunk of a source? Searches the whole collection.

For each collection: total objects, objects returned by near_vector with a limit of all objects
(without and with the access filter), and the ranks of the source's chunks in each.

    uv run python ann_check.py <repository folder> <collection>,<collection> <access level> <source> <question>
"""

import sys
import tomllib
from pathlib import Path

import weaviate
from openai import OpenAI
from weaviate.classes.query import Filter

from rag_advanced.db.collection_definition import CHUNK_COLLECTION_DEFINITION
from rag_advanced.settings import load_secrets

base_dir = Path(sys.argv[1])
collection_names = sys.argv[2].split(",")
access_level = sys.argv[3]
source = sys.argv[4]
question = sys.argv[5]
settings = tomllib.loads((base_dir / "settings.toml").read_text())
vector_name = CHUNK_COLLECTION_DEFINITION.vectors[0].name

load_secrets(base_dir)
vector = OpenAI().embeddings.create(model=settings["embedding"]["model"], input=[question]).data[0].embedding
client = weaviate.connect_to_local()
try:
    for collection_name in collection_names:
        collection = client.collections.get(collection_name)
        total = collection.aggregate.over_all(total_count=True).total_count
        print(f"== {collection_name}: {total} objects")
        for label, chunk_filter in (
            ("no filter", None),
            ("access filter", Filter.by_property("audience").contains_any(settings["access"][access_level])),
        ):
            result = collection.query.near_vector(
                near_vector=vector,
                target_vector=vector_name,
                limit=total,
                filters=chunk_filter,
                return_properties=["source"],
            )
            ranks = [rank for rank, item in enumerate(result.objects, start=1) if item.properties["source"] == source]
            print(f"    {label}: returned {len(result.objects)}, ranks of {source.split('/')[-1]}: {ranks or 'none'}")
finally:
    client.close()
