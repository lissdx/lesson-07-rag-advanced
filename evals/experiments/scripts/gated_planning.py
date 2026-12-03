"""Offline check of a confidence-gated vector planner. Reads the collection only; embeds 9 subjects and 24 questions.

Planner: rank the nine subjects by cosine to the question vector. S = subjects within DELTA of the best one.
Gate: when S holds a broad subject, no subject filter (search wide); otherwise filter by S (a chunk passes when it
has one of S). Outcome per question: wide, safe (every expected file has a subject of S) or cut.
Document subjects come from two sources: the LLM tags stored in the collection, and the vector tags
(the 3 subjects nearest to the mean of the document's chunk vectors).

    uv run python gated_planning.py <repository folder> <collection>
"""

import json
import math
import sys
import tomllib
from collections import defaultdict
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
DELTAS = (0.00, 0.02, 0.04, 0.06)


def normalized(vector):
    length = math.sqrt(sum(x * x for x in vector))
    return [x / length for x in vector]


def cosine(a, b):
    return sum(x * y for x, y in zip(a, b))


base_dir = Path(sys.argv[1])
collection_name = sys.argv[2]
model = tomllib.loads((base_dir / "settings.toml").read_text())["embedding"]["model"]
vector_name = CHUNK_COLLECTION_DEFINITION.vectors[0].name
questions = [
    json.loads(line)
    for line in (base_dir / "evals" / "eval_questions.jsonl").read_text().splitlines()
    if line.strip()
]
questions = [question for question in questions if not question["expect_refusal"]]

load_secrets(base_dir)
openai_client = OpenAI()


def embed(text):
    return normalized(openai_client.embeddings.create(model=model, input=[text]).data[0].embedding)


subject_vectors = {name: embed(f"{name.replace('_', ' ')}: {text}") for name, text in DESCRIPTIONS.items()}

client = weaviate.connect_to_local()
try:
    sums, counts, llm_tags = {}, defaultdict(int), {}
    for item in client.collections.get(collection_name).iterator(
        include_vector=True, return_properties=["source", "subjects"]
    ):
        source = item.properties["source"]
        vector = normalized(item.vector[vector_name])
        sums[source] = [a + b for a, b in zip(sums[source], vector)] if source in sums else list(vector)
        counts[source] += 1
        llm_tags[source] = set(item.properties.get("subjects") or [])
finally:
    client.close()

vector_tags = {}
for source, total in sums.items():
    document = normalized(total)
    ranked = sorted(subject_vectors, key=lambda name: cosine(document, subject_vectors[name]), reverse=True)
    vector_tags[source] = set(ranked[:3])

short = {name: name.split("_")[0] for name in DESCRIPTIONS}
tallies = {(delta, label): defaultdict(int) for delta in DELTAS for label in ("LLM", "vector")}
cuts = defaultdict(list)
REPORT_DELTA = 0.04
chosen_per_question = {}
for question in questions:
    vector = embed(question["question"])
    scores = sorted(((cosine(vector, subject_vectors[name]), name) for name in DESCRIPTIONS), reverse=True)
    best = scores[0][0]
    print(
        f"{question['id']:26} " + ", ".join(f"{short[name]} {score:.2f}" for score, name in scores[:3])
        + f"  gap {scores[0][0] - scores[1][0]:.2f}"
    )
    chosen_per_question[question["id"]] = [name for score, name in scores if score >= best - REPORT_DELTA]
    for delta in DELTAS:
        chosen = {name for score, name in scores if score >= best - delta}
        for label, tags in (("LLM", llm_tags), ("vector", vector_tags)):
            if chosen & BROAD:
                outcome = "wide"
            elif all(tags[source] & chosen for source in question["expected_source"]):
                outcome = "safe"
            else:
                outcome = "cut"
                cuts[(delta, label)].append(question["id"])
            tallies[(delta, label)][outcome] += 1

print(f"\nSubjects per question at delta {REPORT_DELTA:.2f} (* = broad, so no filter):")
for question_id, chosen in chosen_per_question.items():
    marks = ", ".join(name + ("*" if name in BROAD else "") for name in chosen)
    print(f"    {question_id:26} {len(chosen)}: {marks}")
questions_per_subject = defaultdict(int)
for chosen in chosen_per_question.values():
    for name in chosen:
        questions_per_subject[name] += 1
print("Questions per subject: " + ", ".join(f"{name} {count}" for name, count in sorted(questions_per_subject.items())))
print("Documents per subject (vector tags): " + ", ".join(
    f"{name} {sum(1 for tags in vector_tags.values() if name in tags)}" for name in DESCRIPTIONS
))

print("\nDelta | tags   | wide | filtered safely | cut | cut questions")
for delta in DELTAS:
    for label in ("LLM", "vector"):
        tally = tallies[(delta, label)]
        print(
            f"{delta:.2f}  | {label:6} | {tally['wide']:4d} | {tally['safe']:15d} | {tally['cut']:3d} | "
            + ", ".join(cuts[(delta, label)])
        )
