"""Offline check of four rules for tagging documents by vector, with the vector planner for questions.

Reads the collection only; embeds 9 subjects and 24 questions. Subjects: "name: description". Documents: mean of
their chunk vectors. Question side: subjects within DELTA_Q of the leader; a broad subject among them means no filter.
Per document rule: cut questions (an expected file without a chosen subject), filtered and wide questions, and the
mean share of documents that pass the filter of a filtered question.

    uv run python doc_tag_rules.py <repository folder> <collection>
"""

import json
import math
import sys
import tomllib
from pathlib import Path

import weaviate
from openai import OpenAI

from rag_advanced.db.collection_definition import CHUNK_COLLECTION_DEFINITION
from rag_advanced.settings import load_secrets

DESCRIPTIONS = {  # from the lab, 02-filtering/subjects.py
    "pay_and_benefits": "compensation, insurance, retirement, perks, allowances",
    "time_off_and_leave": "vacation, holidays, sabbatical, parental/medical leave",
    "severance_and_termination": "severance pay + the offboarding/termination process",
    "hiring_and_onboarding": "recruiting, interviewing, new-hire onboarding",
    "careers_titles_and_promotions": "levels, titles, career growth, promotions",
    "performance_and_feedback": "reviews, performance management, feedback, coaching, recognition",
    "managing_people": "1:1s, manager standards, difficult conversations, boundaries",
    "devices_security_and_systems": "work devices, internal tools, access, moonlighting/conflicts",
    "company_culture_and_norms": "rituals, how we work, getting started, general guidance",
}
BROAD = {"managing_people", "company_culture_and_norms"}
DELTA_Q = 0.04
DELTA_D = 0.04


def normalized(vector):
    length = math.sqrt(sum(x * x for x in vector))
    return [x / length for x in vector]


def cosine(a, b):
    return sum(x * y for x, y in zip(a, b))


def top3(ranked):
    return {name for _, name in ranked[:3]}


def sector(ranked):
    return {name for score, name in ranked if score >= ranked[0][0] - DELTA_D}


def sector_min2(ranked):
    chosen = sector(ranked)
    return chosen if len(chosen) >= 2 else {name for _, name in ranked[:2]}


def sector_one_narrow(ranked):
    chosen = sector(ranked)
    if not chosen - BROAD:
        chosen.add(next(name for _, name in ranked if name not in BROAD))
    return chosen


def sector_min3(ranked):
    chosen = sector(ranked)
    return chosen if len(chosen) >= 3 else {name for _, name in ranked[:3]}


RULES = {
    "top 3": top3,
    "sector": sector,
    "sector + min 2": sector_min2,
    "sector + min 3": sector_min3,
    "sector + 1 narrow": sector_one_narrow,
}

base_dir = Path(sys.argv[1])
collection_name = sys.argv[2]
model = tomllib.loads((base_dir / "settings.toml").read_text())["embedding"]["model"]
vector_name = CHUNK_COLLECTION_DEFINITION.vectors[0].name
load_secrets(base_dir)
openai_client = OpenAI()


def embed(text):
    return normalized(openai_client.embeddings.create(model=model, input=[text]).data[0].embedding)


subjects = {name: embed(f"{name.replace('_', ' ')}: {text}") for name, text in DESCRIPTIONS.items()}
client = weaviate.connect_to_local()
try:
    sums = {}
    for item in client.collections.get(collection_name).iterator(include_vector=True, return_properties=["source"]):
        source = item.properties["source"]
        vector = normalized(item.vector[vector_name])
        sums[source] = [a + b for a, b in zip(sums[source], vector)] if source in sums else list(vector)
finally:
    client.close()
ranked_documents = {
    source: sorted(((cosine(normalized(total), subjects[name]), name) for name in subjects), reverse=True)
    for source, total in sums.items()
}

questions = [
    json.loads(line)
    for line in (base_dir / "evals" / "eval_questions.jsonl").read_text().splitlines()
    if line.strip()
]
questions = [question for question in questions if not question["expect_refusal"]]
question_subjects = {}
for question in questions:
    vector = embed(question["question"])
    ranked = sorted(((cosine(vector, subjects[name]), name) for name in subjects), reverse=True)
    question_subjects[question["id"]] = {name for score, name in ranked if score >= ranked[0][0] - DELTA_Q}

for gate in (True, False):
  print(f"\nBroad gate {'on' if gate else 'off (always filter)'}")
  print(f"{'document rule':18} | tags per doc | cut | filtered | wide | docs passing a filter | cut questions")
  for label, rule in RULES.items():
    tags = {source: rule(ranked) for source, ranked in ranked_documents.items()}
    cut, filtered, wide, shares = [], 0, 0, []
    for question in questions:
        chosen = question_subjects[question["id"]]
        if gate and chosen & BROAD:
            wide += 1
            continue
        filtered += 1
        shares.append(sum(1 for source in tags if tags[source] & chosen) / len(tags))
        if not all(tags[source] & chosen for source in question["expected_source"]):
            cut.append(question["id"])
    per_doc = sum(len(value) for value in tags.values()) / len(tags)
    share = sum(shares) / len(shares) if shares else 0.0
    print(
        f"{label:18} | {per_doc:12.2f} | {len(cut):3d} | {filtered:8d} | {wide:4d} | {share:21.0%} | {', '.join(cut)}"
    )
