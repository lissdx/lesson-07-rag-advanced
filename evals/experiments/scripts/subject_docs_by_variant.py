"""How many documents carry each subject, for two subject texts: "name: description" and the same with an audience phrase.

Reads the collection only; embeds 18 subject texts. A document's vector is the mean of its chunk vectors. A document
carries a subject when the subject is within DELTA of the document's best subject (the same sector rule as for
questions); the top-3 rule is shown too.

    uv run python subject_docs_by_variant.py <repository folder> <collection>
"""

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
DELTAS = (0.02, 0.04, 0.06)


def normalized(vector):
    length = math.sqrt(sum(x * x for x in vector))
    return [x / length for x in vector]


def cosine(a, b):
    return sum(x * y for x, y in zip(a, b))


base_dir = Path(sys.argv[1])
collection_name = sys.argv[2]
model = tomllib.loads((base_dir / "settings.toml").read_text())["embedding"]["model"]
vector_name = CHUNK_COLLECTION_DEFINITION.vectors[0].name
load_secrets(base_dir)
openai_client = OpenAI()


def embed(text):
    return normalized(openai_client.embeddings.create(model=model, input=[text]).data[0].embedding)


names = list(DESCRIPTIONS)
variants = {
    "name: description": {name: embed(f"{name.replace('_', ' ')}: {DESCRIPTIONS[name]}") for name in names},
    "with audience": {
        name: embed(f"{name.replace('_', ' ')}: {DESCRIPTIONS[name]}. {AUDIENCE[name].capitalize()}.") for name in names
    },
}

client = weaviate.connect_to_local()
try:
    sums, audience_of = {}, {}
    for item in client.collections.get(collection_name).iterator(
        include_vector=True, return_properties=["source", "audience"]
    ):
        source = item.properties["source"]
        vector = normalized(item.vector[vector_name])
        sums[source] = [a + b for a, b in zip(sums[source], vector)] if source in sums else list(vector)
        audience_of[source] = item.properties["audience"]
finally:
    client.close()
documents = {source: normalized(total) for source, total in sums.items()}

header = " | ".join(f"sector {delta:.2f}" for delta in DELTAS) + " | top 3"
print(f"Documents per subject, 'name: description' -> 'with audience' (of {len(documents)}; all/manager)")
print(f"{'subject':30} | {header}")
counts = defaultdict(dict)
for label, vectors in variants.items():
    for source, document in documents.items():
        scores = sorted(((cosine(document, vectors[name]), name) for name in names), reverse=True)
        for delta in DELTAS:
            for score, name in scores:
                if score >= scores[0][0] - delta:
                    key = (label, f"sector {delta:.2f}", name, audience_of[source])
                    counts[key] = counts.get(key, 0) + 1
        for _, name in scores[:3]:
            key = (label, "top 3", name, audience_of[source])
            counts[key] = counts.get(key, 0) + 1


def cell(rule, name):
    parts = []
    for label in variants:
        total = counts.get((label, rule, name, "all"), 0) + counts.get((label, rule, name, "manager"), 0)
        manager = counts.get((label, rule, name, "manager"), 0)
        parts.append(f"{total:2d} ({total - manager}/{manager})")
    return " -> ".join(parts)


for name in names:
    rules = [f"sector {delta:.2f}" for delta in DELTAS] + ["top 3"]
    print(f"{name:30} | " + " | ".join(cell(rule, name) for rule in rules))
