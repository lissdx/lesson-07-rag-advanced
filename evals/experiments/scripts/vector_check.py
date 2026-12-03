"""Does the stored vector of each chunk of a source match a fresh embedding of its stored text? Reads collections only.

Prints per chunk: cosine(stored vector, question vector) and cosine(stored vector, fresh embedding of the stored text).

    uv run python vector_check.py <repository folder> <collection>,<collection> <source> <question>
"""

import math
import sys
import tomllib
from pathlib import Path

import weaviate
from openai import OpenAI
from weaviate.classes.query import Filter

from rag_advanced.db.collection_definition import CHUNK_COLLECTION_DEFINITION
from rag_advanced.settings import load_secrets


def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


base_dir = Path(sys.argv[1])
collection_names = sys.argv[2].split(",")
source = sys.argv[3]
question = sys.argv[4]
model = tomllib.loads((base_dir / "settings.toml").read_text())["embedding"]["model"]
vector_name = CHUNK_COLLECTION_DEFINITION.vectors[0].name

load_secrets(base_dir)
openai_client = OpenAI()


def embed(text):
    return openai_client.embeddings.create(model=model, input=[text]).data[0].embedding


question_vector = embed(question)
client = weaviate.connect_to_local()
try:
    for collection_name in collection_names:
        response = client.collections.get(collection_name).query.fetch_objects(
            filters=Filter.by_property("source").equal(source),
            limit=100,
            return_properties=["text"],
            include_vector=True,
        )
        print(f"== {collection_name}")
        for item in response.objects:
            stored = item.vector[vector_name]
            fresh = embed(item.properties["text"])
            start = " ".join(item.properties["text"].split())[:40]
            print(f"    question {cosine(stored, question_vector):.3f}  own text {cosine(stored, fresh):.3f} | {start}")
finally:
    client.close()
