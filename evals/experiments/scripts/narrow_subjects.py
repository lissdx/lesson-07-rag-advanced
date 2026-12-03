"""Which subjects the vector planner gives to the questions of a file, and whether the expected file passes the filter.

Reads the collection only; embeds 9 subjects and the questions. Question subjects: the sector within DELTA of the leader.
Document subjects: the top 3 by vector (mean of the chunk vectors); the stored LLM tags are shown for comparison.

    uv run python narrow_subjects.py <repository folder> <collection> <questions file>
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
DELTA = 0.04


def normalized(vector):
    length = math.sqrt(sum(x * x for x in vector))
    return [x / length for x in vector]


def cosine(a, b):
    return sum(x * y for x, y in zip(a, b))


base_dir = Path(sys.argv[1])
collection_name = sys.argv[2]
questions_file = Path(sys.argv[3])
model = tomllib.loads((base_dir / "settings.toml").read_text())["embedding"]["model"]
vector_name = CHUNK_COLLECTION_DEFINITION.vectors[0].name
load_secrets(base_dir)
openai_client = OpenAI()


def embed(text):
    return normalized(openai_client.embeddings.create(model=model, input=[text]).data[0].embedding)


subjects = {name: embed(f"{name.replace('_', ' ')}: {text}") for name, text in DESCRIPTIONS.items()}
client = weaviate.connect_to_local()
try:
    sums, llm_tags = {}, {}
    for item in client.collections.get(collection_name).iterator(
        include_vector=True, return_properties=["source", "subjects"]
    ):
        source = item.properties["source"]
        vector = normalized(item.vector[vector_name])
        sums[source] = [a + b for a, b in zip(sums[source], vector)] if source in sums else list(vector)
        llm_tags[source] = sorted(item.properties.get("subjects") or [])
finally:
    client.close()
vector_tags = {
    source: [name for _, name in sorted(((cosine(normalized(total), subjects[n]), n) for n in subjects), reverse=True)[:3]]
    for source, total in sums.items()
}

short = {name: name.split("_")[0] for name in DESCRIPTIONS}
for line in questions_file.read_text().splitlines():
    if not line.strip():
        continue
    question = json.loads(line)
    ranked = sorted(((cosine(embed(question["question"]), subjects[name]), name) for name in subjects), reverse=True)
    chosen = {name for score, name in ranked if score >= ranked[0][0] - DELTA}
    print(f"{question['id']} ({question['access_level']}): {question['question']}")
    print("    subjects: " + ", ".join(f"{short[name]} {score:.2f}" for score, name in ranked[:4]))
    print(f"    sector: {', '.join(sorted(short[name] for name in chosen))}")
    for source in question["expected_source"]:
        passes_vector = bool(set(vector_tags[source]) & chosen)
        passes_llm = bool(set(llm_tags[source]) & chosen)
        print(
            f"    {source}: vector tags {', '.join(short[n] for n in vector_tags[source])} -> "
            f"{'passes' if passes_vector else 'CUT'}; LLM tags {', '.join(short[n] for n in llm_tags[source])} -> "
            f"{'passes' if passes_llm else 'CUT'}"
        )
