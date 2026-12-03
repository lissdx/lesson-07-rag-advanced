"""Does the plain retriever return the same chunks in the same order every time? Reads collections only.

Each run embeds every answerable question anew (a fresh embedding call) and takes the top 10 chunks
of each collection, with the access filter only. Compares the runs per question: same chunks in the
same order, same chunks in another order, or other chunks. Also reports how much the question
vectors of the runs differ.

    uv run python retrieval_repeat.py <repository folder> <runs> <K> <collection> [<collection> ...]
"""

import json
import math
import sys
import tomllib
from pathlib import Path

import weaviate
from openai import OpenAI
from weaviate.classes.query import Filter

from rag_advanced.db.collection_definition import CHUNK_COLLECTION_DEFINITION
from rag_advanced.settings import load_secrets

base_dir = Path(sys.argv[1])
runs = int(sys.argv[2])
K = int(sys.argv[3])
names = sys.argv[4:]
settings = tomllib.loads((base_dir / "settings.toml").read_text())
vector_name = CHUNK_COLLECTION_DEFINITION.vectors[0].name
questions = [
    json.loads(line)
    for line in (base_dir / "evals" / "eval_questions.jsonl").read_text().splitlines()
    if line.strip()
]
questions = [question for question in questions if not question["expect_refusal"]]


def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


load_secrets(base_dir)
openai_client = OpenAI()
client = weaviate.connect_to_local()
try:
    vectors = {question["id"]: [] for question in questions}
    tops = {(name, question["id"]): [] for name in names for question in questions}
    for _ in range(runs):
        for question in questions:
            vector = openai_client.embeddings.create(
                model=settings["embedding"]["model"], input=[question["question"]]
            ).data[0].embedding
            vectors[question["id"]].append(vector)
            for name in names:
                result = client.collections.get(name).query.near_vector(
                    near_vector=vector,
                    target_vector=vector_name,
                    limit=K,
                    filters=Filter.by_property("audience").contains_any(settings["access"][question["access_level"]]),
                    return_properties=[],
                )
                tops[(name, question["id"])].append([str(item.uuid) for item in result.objects])

    identical_vectors = sum(1 for runs_of in vectors.values() if all(v == runs_of[0] for v in runs_of))
    lowest = min(cosine(runs_of[0], v) for runs_of in vectors.values() for v in runs_of[1:])
    print(f"Question vectors identical in all {runs} runs: {identical_vectors}/{len(questions)}; lowest cosine between runs {lowest:.6f}")
    for name in names:
        same_order = same_set = other = 0
        notes = []
        for question in questions:
            lists = tops[(name, question["id"])]
            if all(chunks == lists[0] for chunks in lists):
                same_order += 1
            elif all(set(chunks) == set(lists[0]) for chunks in lists):
                same_set += 1
                notes.append(f"    {question['id']}: same chunks, other order")
            else:
                other += 1
                differing = max(len(set(lists[0]) ^ set(chunks)) // 2 for chunks in lists)
                notes.append(f"    {question['id']}: up to {differing} of {K} chunks differ")
        print(f"== {name}: same order {same_order}, same chunks other order {same_set}, other chunks {other} (of {len(questions)})")
        if notes:
            print("\n".join(notes))
finally:
    client.close()
