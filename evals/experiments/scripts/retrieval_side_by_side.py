"""One run: the same question to two collections, plain vector search, top 10; tables of both, side by side.

Chunks of two chunkings are never the same objects, so the comparison is by file at each position.
Writes a Markdown file with a summary per question and the ten positions of each question, and
prints the summary.

    uv run python retrieval_side_by_side.py <repository folder> <collection A> <collection B> <output.md> [<K>]
"""

import json
import sys
import tomllib
from pathlib import Path

import weaviate
from openai import OpenAI
from weaviate.classes.query import Filter, MetadataQuery

from rag_advanced.db.collection_definition import CHUNK_COLLECTION_DEFINITION
from rag_advanced.settings import load_secrets

base_dir = Path(sys.argv[1])
name_a, name_b = sys.argv[2], sys.argv[3]
output = Path(sys.argv[4])
K = int(sys.argv[5]) if len(sys.argv) > 5 else 10
settings = tomllib.loads((base_dir / "settings.toml").read_text())
vector_name = CHUNK_COLLECTION_DEFINITION.vectors[0].name
questions = [
    json.loads(line)
    for line in (base_dir / "evals" / "eval_questions.jsonl").read_text().splitlines()
    if line.strip()
]
questions = [question for question in questions if not question["expect_refusal"]]


def short(source):
    return source.replace("handbook/", "hb/").replace("manager_playbook/", "mp/")


load_secrets(base_dir)
openai_client = OpenAI()
client = weaviate.connect_to_local()
summary = [
    f"| Question | Same file at position (of {K}) | Same files (Jaccard) | Identical order | Expected file rank A / B | Expected files in top {K} A / B |",
    "| --- | --- | --- | --- | --- | --- |",
]
details = []
try:
    for question in questions:
        vector = openai_client.embeddings.create(model=settings["embedding"]["model"], input=[question["question"]]).data[0].embedding
        tops = []
        for name in (name_a, name_b):
            result = client.collections.get(name).query.near_vector(
                near_vector=vector,
                target_vector=vector_name,
                limit=K,
                filters=Filter.by_property("audience").contains_any(settings["access"][question["access_level"]]),
                return_properties=["source"],
                return_metadata=MetadataQuery(distance=True),
            )
            tops.append([(item.properties["source"], 1 - item.metadata.distance) for item in result.objects])
        files_a = [source for source, _ in tops[0]]
        files_b = [source for source, _ in tops[1]]
        same_positions = sum(1 for a, b in zip(files_a, files_b) if a == b)
        jaccard = len(set(files_a) & set(files_b)) / len(set(files_a) | set(files_b))
        ranks = [
            min((files.index(source) + 1 for source in question["expected_source"] if source in files), default="-")
            for files in (files_a, files_b)
        ]
        identical = "yes" if files_a == files_b else "no"
        expected = question["expected_source"]
        found = [sum(1 for source in expected if source in files) for files in (files_a, files_b)]
        found_text = f"{found[0]}/{len(expected)} / {found[1]}/{len(expected)}"
        summary.append(
            f"| {question['id']} | {same_positions} | {jaccard:.2f} | {identical} | {ranks[0]} / {ranks[1]} | {found_text} |"
        )
        details.append(f"\n### {question['id']}\n\n{question['question']}\n\nExpected: {', '.join(short(s) for s in question['expected_source'])}\n")
        details.append(f"| # | {name_a} | cosine | {name_b} | cosine | Same |")
        details.append("| --- | --- | --- | --- | --- | --- |")
        for position, ((a, score_a), (b, score_b)) in enumerate(zip(tops[0], tops[1]), start=1):
            details.append(f"| {position} | {short(a)} | {score_a:.3f} | {short(b)} | {score_b:.3f} | {'=' if a == b else ''} |")
finally:
    client.close()

text = (
    f"# Plain retrieval, top {K}: {name_a} against {name_b}\n\n"
    "One run, the question as it is, embedding, vector search with the access filter only. "
    "Compared by file at each position.\n\n" + "\n".join(summary) + "\n\n## The ten positions per question\n" + "\n".join(details) + "\n"
)
output.write_text(text)
print("\n".join(summary))
print(f"\n-> {output}")
