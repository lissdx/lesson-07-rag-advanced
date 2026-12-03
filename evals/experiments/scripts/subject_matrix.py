"""Document x subject cosine matrix: subjects as embedded descriptions, documents as the mean of their chunk vectors.

Reads the collection only. Embeds the nine subject descriptions (9 calls). Prints, per document, its subjects
sorted by cosine with the LLM tags it carries, then per subject how many documents pass a few thresholds,
and the spread of all cosines.

    uv run python subject_matrix.py <repository folder> <collection>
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
THRESHOLDS = (0.30, 0.35, 0.40, 0.45)


def normalized(vector):
    length = math.sqrt(sum(x * x for x in vector))
    return [x / length for x in vector]


def cosine(a, b):
    return sum(x * y for x, y in zip(a, b))  # both normalized


base_dir = Path(sys.argv[1])
collection_name = sys.argv[2]
model = tomllib.loads((base_dir / "settings.toml").read_text())["embedding"]["model"]
vector_name = CHUNK_COLLECTION_DEFINITION.vectors[0].name

load_secrets(base_dir)
openai_client = OpenAI()
subject_vectors = {
    name: normalized(
        openai_client.embeddings.create(model=model, input=[f"{name.replace('_', ' ')}: {text}"]).data[0].embedding
    )
    for name, text in DESCRIPTIONS.items()
}

client = weaviate.connect_to_local()
try:
    sums = {}
    counts = defaultdict(int)
    tags = {}
    for item in client.collections.get(collection_name).iterator(
        include_vector=True, return_properties=["source", "subjects"]
    ):
        source = item.properties["source"]
        vector = normalized(item.vector[vector_name])
        sums[source] = [a + b for a, b in zip(sums[source], vector)] if source in sums else list(vector)
        counts[source] += 1
        tags[source] = sorted(item.properties.get("subjects") or [])
finally:
    client.close()

short = {name: name.split("_")[0] for name in DESCRIPTIONS}
all_scores = []
passing = {name: {threshold: 0 for threshold in THRESHOLDS} for name in DESCRIPTIONS}
for source in sorted(sums):
    document = normalized([x / counts[source] for x in sums[source]])
    scores = sorted(((cosine(document, vector), name) for name, vector in subject_vectors.items()), reverse=True)
    all_scores.extend(score for score, _ in scores)
    for score, name in scores:
        for threshold in THRESHOLDS:
            passing[name][threshold] += score >= threshold
    top = ", ".join(f"{short[name]} {score:.2f}" for score, name in scores[:4])
    llm = ", ".join(short[name] for name in tags[source])
    print(f"{source.split('/')[-1][:34]:34} | {top} | LLM: {llm}")

print("\nDocuments per subject at cosine >= " + " / ".join(f"{t:.2f}" for t in THRESHOLDS))
for name in DESCRIPTIONS:
    print(f"    {name:30} " + " / ".join(f"{passing[name][t]:2d}" for t in THRESHOLDS))
all_scores.sort()
print(
    f"\nAll {len(all_scores)} cosines: lowest {all_scores[0]:.2f}, median {all_scores[len(all_scores) // 2]:.2f}, "
    f"highest {all_scores[-1]:.2f}"
)
