"""Primitive search: the question as it is -> embedding -> plain vector search, only the access filter.

No planner, no subject filter, no rewriting, no reranker. Reads the collections only.
Prints, per collection, Recall@10 by files and the rank of the first chunk of every expected file
among the first 50 chunks.

    uv run python primitive_search.py <repository folder> <collection> <collection> ...
"""

import json
import sys
import tomllib
from pathlib import Path

import weaviate
from openai import OpenAI
from weaviate.classes.query import Filter

from rag_advanced.db.collection_definition import CHUNK_COLLECTION_DEFINITION
from rag_advanced.settings import load_secrets

DEPTH = 50
K = 10

base_dir = Path(sys.argv[1])
collection_names = sys.argv[2:]
settings = tomllib.loads((base_dir / "settings.toml").read_text())
groups_by_access_level = settings["access"]
embedding_model = settings["embedding"]["model"]
vector_name = CHUNK_COLLECTION_DEFINITION.vectors[0].name

questions = [
    json.loads(line)
    for line in (base_dir / "evals" / "eval_questions.jsonl").read_text().splitlines()
    if line.strip()
]
questions = [question for question in questions if not question["expect_refusal"]]

load_secrets(base_dir)
openai_client = OpenAI()
vectors = {}
for question in questions:
    response = openai_client.embeddings.create(model=embedding_model, input=[question["question"]])
    vectors[question["id"]] = response.data[0].embedding

client = weaviate.connect_to_local()
try:
    for collection_name in collection_names:
        collection = client.collections.get(collection_name)
        found_files = 0
        expected_files = 0
        reciprocal_ranks = []
        lines = []
        for question in questions:
            groups = groups_by_access_level[question["access_level"]]
            result = collection.query.near_vector(
                near_vector=vectors[question["id"]],
                target_vector=vector_name,
                limit=DEPTH,
                filters=Filter.by_property("audience").contains_any(groups),
                return_properties=["source"],
            )
            sources = [item.properties["source"] for item in result.objects]
            ranks = []
            expected_ranks = [sources.index(source) + 1 for source in question["expected_source"] if source in sources]
            reciprocal_ranks.append(1 / min(expected_ranks) if expected_ranks else 0.0)
            for source in question["expected_source"]:
                expected_files += 1
                rank = sources.index(source) + 1 if source in sources else None
                if rank is not None and rank <= K:
                    found_files += 1
                ranks.append(f"{source.split('/')[-1]} rank {rank if rank else f'>{DEPTH}'}")
            if any(not part.endswith(tuple(f" rank {n}" for n in range(1, K + 1))) for part in ranks):
                lines.append(f"    {question['id']}: " + ", ".join(ranks))
        mrr = sum(reciprocal_ranks) / len(reciprocal_ranks)
        print(
            f"== {collection_name}: Recall@{K} by files {found_files}/{expected_files} = {found_files / expected_files:.2f}, "
            f"MRR (first expected chunk) {mrr:.2f}"
        )
        print("\n".join(lines) if lines else "    every expected file in the first 10")
finally:
    client.close()
