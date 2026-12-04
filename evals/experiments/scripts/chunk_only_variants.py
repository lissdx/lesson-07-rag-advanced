"""Offline check of the subject filter: chunk subjects from the document, from the chunk, or both.

    uv --directory <repo> run python chunk_only_variants.py <question vector cache>

Embeds each answerable question once with the project's query embedding strategy, unless the cache file
already holds its vector, and saves the cache; everything else reads NovaOpsChunk and NovaOpsSubject.
No LLM call, nothing in the project is written.

Planner: the sector of DELTA around the best subject of the question, filled up to a minimum (1, 2, 3).
Chunk subjects:
  doc             the subjects the chunk carries today (its document's);
  doc+chunk       those plus the chunk's own sector of DELTA;
  chunk min N     the chunk's own sector of DELTA only, filled up to N.
A chunk passes when it shares a subject with the question and its audience is readable. A single_fact
question passes when one expected file has a passing chunk; any other when all do.
"""

import json
import math
import sys
from pathlib import Path

import weaviate
from openai import OpenAI as OpenAIClient

from rag_advanced.query.query_pipeline.processors.query_embedding.strategy.query_embedding_strategy_factory import (
    QueryEmbeddingStrategyFactory,
)
from rag_advanced.settings import load_secrets, load_settings

DELTA = 0.04
GROUPS = {"employee": {"all"}, "manager": {"all", "manager"}}


def normalized(vector):
    length = math.sqrt(sum(value * value for value in vector))
    return [value / length for value in vector]


def ranked(vector, subject_vectors):
    scores = [(sum(a * b for a, b in zip(vector, other)), name) for name, other in subject_vectors.items()]
    return sorted(scores, key=lambda item: (-item[0], item[1]))


def sector(scores, minimum):
    edge = scores[0][0] - DELTA
    inside = [name for score, name in scores if score >= edge]
    return set(inside) if len(inside) >= minimum else {name for _, name in scores[:minimum]}


cache_path = Path(sys.argv[1])
cache = json.loads(cache_path.read_text()) if cache_path.exists() else {}
settings = load_settings()
questions = [json.loads(line) for line in Path("evals/eval_questions.jsonl").read_text().splitlines() if line.strip()]
questions = [question for question in questions if not question["expect_refusal"]]

missing = [question for question in questions if question["id"] not in cache]
if missing:
    load_secrets(settings.base_dir)
    with OpenAIClient() as openai_client:
        strategy = QueryEmbeddingStrategyFactory.create(settings, openai_client)
        for question in missing:
            cache[question["id"]] = list(strategy.embed(question["question"]))
    cache_path.write_text(json.dumps(cache))
print(f"embedding requests made: {len(missing)}")

client = weaviate.connect_to_local()
try:
    subject_vectors = {
        item.properties["name"]: normalized(item.vector["subject"])
        for item in client.collections.use("NovaOpsSubject").iterator(include_vector=True, return_properties=["name"])
    }
    chunks = [
        {
            "source": item.properties["source"],
            "audience": item.properties["audience"],
            "doc": set(item.properties["subjects"]),
            "own": ranked(normalized(item.vector["default"]), subject_vectors),
        }
        for item in client.collections.use("NovaOpsChunk").iterator(
            include_vector=True, return_properties=["source", "audience", "subjects"]
        )
    ]
finally:
    client.close()

rules = ["doc", "doc+chunk", "chunk min 1", "chunk min 2", "chunk min 3", "chunk 2 to 3", "chunk top 3"]
for chunk in chunks:
    chunk["doc+chunk"] = chunk["doc"] | sector(chunk["own"], 1)
    for minimum in (1, 2, 3):
        chunk[f"chunk min {minimum}"] = sector(chunk["own"], minimum)
    # The sector filled up to 2 and cut to the 3 nearest; and exactly the 3 nearest.
    in_order = [name for _, name in chunk["own"]]
    chunk["chunk 2 to 3"] = set(sorted(sector(chunk["own"], 2), key=in_order.index)[:3])
    chunk["chunk top 3"] = set(in_order[:3])

question_scores = {q["id"]: ranked(normalized(cache[q["id"]]), subject_vectors) for q in questions}
print(f"{len(questions)} answerable questions, {len(chunks)} chunks, delta {DELTA}\n")
print(f"{'chunk subjects':15} {'per chunk':>9}  {'planner min':>11}  {'pass':>5}  {'chunks searched':>15}  missed")
for rule in rules:
    per_chunk = sum(len(chunk[rule]) for chunk in chunks) / len(chunks)
    for minimum in (1, 2, 3):
        passed, shares, missed = 0, [], []
        for question in questions:
            planned = sector(question_scores[question["id"]], minimum)
            readable = [c for c in chunks if c["audience"] in GROUPS[question["access_level"]]]
            passing = [c for c in readable if c[rule] & planned]
            shares.append(len(passing) / len(readable))
            found = {c["source"] for c in passing}
            expected = question["expected_source"]
            ok = any(s in found for s in expected) if question["category"] == "single_fact" else all(
                s in found for s in expected
            )
            passed += ok
            if not ok:
                missed.append(question["id"])
        share = sum(shares) / len(shares)
        print(
            f"{rule:15} {per_chunk:>9.2f}  {minimum:>11}  {passed:>2}/{len(questions)}  {share:>14.0%}  "
            f"{', '.join(missed) or '-'}"
        )
