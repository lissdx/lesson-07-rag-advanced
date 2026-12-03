"""How different are the top 10 of a plain vector search on two collections? Reads collections only.

Per answerable question: the files of the top 10 chunks in each collection, their overlap, whether the
first file is the same, and the rank of the first expected file in each.

    uv run python retrieval_overlap.py <repository folder> <collection A> <collection B>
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

K = 10
base_dir = Path(sys.argv[1])
names = sys.argv[2:4]
settings = tomllib.loads((base_dir / "settings.toml").read_text())
vector_name = CHUNK_COLLECTION_DEFINITION.vectors[0].name
questions = [
    json.loads(line)
    for line in (base_dir / "evals" / "eval_questions.jsonl").read_text().splitlines()
    if line.strip()
]
questions = [question for question in questions if not question["expect_refusal"]]

load_secrets(base_dir)
openai_client = OpenAI()
client = weaviate.connect_to_local()
try:
    same_first = 0
    overlaps = []
    for question in questions:
        vector = openai_client.embeddings.create(model=settings["embedding"]["model"], input=[question["question"]]).data[0].embedding
        tops = []
        for name in names:
            result = client.collections.get(name).query.near_vector(
                near_vector=vector,
                target_vector=vector_name,
                limit=K,
                filters=Filter.by_property("audience").contains_any(settings["access"][question["access_level"]]),
                return_properties=["source"],
            )
            tops.append([item.properties["source"] for item in result.objects])
        files = [set(top) for top in tops]
        overlap = len(files[0] & files[1]) / len(files[0] | files[1])
        overlaps.append(overlap)
        same_first += tops[0][0] == tops[1][0]
        first_expected = [
            min((top.index(source) + 1 for source in question["expected_source"] if source in top), default=None)
            for top in tops
        ]
        print(
            f"{question['id']:28} files {len(files[0]):2d}/{len(files[1]):2d}  overlap {overlap:.2f}  "
            f"first same {tops[0][0] == tops[1][0]!s:5}  expected at {first_expected[0]} / {first_expected[1]}"
        )
    print(f"\nsame first file {same_first}/{len(questions)}; mean overlap of the top-{K} files {sum(overlaps) / len(overlaps):.2f}")
finally:
    client.close()
