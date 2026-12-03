"""Subject vectors from three texts: description alone, "name: description", "name: related to the topics description".

No database access. For each variant: how distinct the subjects are (cosines between subjects), and over the 24
answerable questions the leader's cosine, the gap to the second subject, and how many subjects fall in the sector
(within DELTA of the leader). Also how many leaders differ from the "name: description" variant.

    uv run python subject_text_variants.py <repository folder>
"""

import json
import math
import sys
import tomllib
from pathlib import Path

from openai import OpenAI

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
DELTA = 0.04
AUDIENCE = {  # Athena's judgment, for the experiment only
    "pay_and_benefits": "mostly relevant to employees",
    "time_off_and_leave": "mostly relevant to employees",
    "severance_and_termination": "relevant to both employees and managers",
    "hiring_and_onboarding": "relevant to both employees and managers",
    "careers_titles_and_promotions": "relevant to both employees and managers",
    "performance_and_feedback": "relevant to both employees and managers",
    "managing_people": "mostly relevant to managers",
    "devices_security_and_systems": "mostly relevant to employees",
    "company_culture_and_norms": "relevant to both employees and managers",
}
TEMPLATES = {
    "description": lambda name, text: text,
    "name: description": lambda name, text: f"{name}: {text}",
    "name: related to the topics description": lambda name, text: f"{name}: related to the topics {text}",
    "name: description. audience": lambda name, text: (
        f"{name}: {text}. {AUDIENCE[name.replace(' ', '_')].capitalize()}."
    ),
}


def normalized(vector):
    length = math.sqrt(sum(x * x for x in vector))
    return [x / length for x in vector]


def cosine(a, b):
    return sum(x * y for x, y in zip(a, b))


base_dir = Path(sys.argv[1])
model = tomllib.loads((base_dir / "settings.toml").read_text())["embedding"]["model"]
load_secrets(base_dir)
openai_client = OpenAI()


def embed(text):
    return normalized(openai_client.embeddings.create(model=model, input=[text]).data[0].embedding)


names = list(DESCRIPTIONS)
variants = {
    label: {name: embed(template(name.replace("_", " "), DESCRIPTIONS[name])) for name in names}
    for label, template in TEMPLATES.items()
}
questions = [
    json.loads(line)
    for line in (base_dir / "evals" / "eval_questions.jsonl").read_text().splitlines()
    if line.strip()
]
questions = [question for question in questions if not question["expect_refusal"]]
question_vectors = {question["id"]: embed(question["question"]) for question in questions}

leaders = {}
print(f"{'variant':42} | between subjects mean / max | leader mean | gap mean / min | sector size mean / max")
for label, vectors in variants.items():
    pairs = [cosine(vectors[a], vectors[b]) for i, a in enumerate(names) for b in names[i + 1 :]]
    leader_scores, gaps, sizes = [], [], []
    leaders[label] = {}
    for question_id, vector in question_vectors.items():
        scores = sorted(((cosine(vector, vectors[name]), name) for name in names), reverse=True)
        leaders[label][question_id] = scores[0][1]
        leader_scores.append(scores[0][0])
        gaps.append(scores[0][0] - scores[1][0])
        sizes.append(sum(1 for score, _ in scores if score >= scores[0][0] - DELTA))
    print(
        f"{label:42} | {sum(pairs) / len(pairs):.2f} / {max(pairs):.2f}"
        f"                  | {sum(leader_scores) / len(leader_scores):.2f}"
        f"        | {sum(gaps) / len(gaps):.3f} / {min(gaps):.3f}"
        f"  | {sum(sizes) / len(sizes):.2f} / {max(sizes)}"
    )

reference = leaders["name: description"]
access = {question["id"]: question["access_level"] for question in questions}
for label in variants:
    changed = [
        f"{question_id} ({access[question_id]}: {reference[question_id].split('_')[0]} -> {leaders[label][question_id].split('_')[0]})"
        for question_id in reference
        if leaders[label][question_id] != reference[question_id]
    ]
    print(f"Leaders different from 'name: description' in {label}: {len(changed)} {', '.join(changed)}")

groups = {
    "employees": [name for name in names if AUDIENCE[name].startswith("mostly relevant to employees")],
    "both": [name for name in names if AUDIENCE[name].startswith("relevant to both")],
    "managers": [name for name in names if AUDIENCE[name].startswith("mostly relevant to managers")],
}
print("\nMean cosine within and between audience groups (name: description -> with audience):")
for first in groups:
    for second in groups:
        if list(groups).index(second) < list(groups).index(first):
            continue
        values = {}
        for label in ("name: description", "name: description. audience"):
            vectors = variants[label]
            pairs = [
                cosine(vectors[a], vectors[b])
                for a in groups[first]
                for b in groups[second]
                if a != b and (first != second or names.index(a) < names.index(b))
            ]
            values[label] = sum(pairs) / len(pairs) if pairs else float("nan")
        print(f"    {first:9} x {second:9} {values['name: description']:.2f} -> {values['name: description. audience']:.2f}")
print("\nShift of each subject vector (name: description -> with audience):")
for name in names:
    print(f"    {name:30} {cosine(variants['name: description'][name], variants['name: description. audience'][name]):.3f}")
