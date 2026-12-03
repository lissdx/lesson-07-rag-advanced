"""Create the collection NovaOpsSubject and fill it with the nine subjects and their vectors.

Each object: name (the key; its UUID is derived from it), description, and one self-provided vector
named "subject": the embedding of "<name with spaces>: <description>". Flat index, cosine distance.
Stops without changes when the collection already exists. Touches no other collection.

    uv run python create_subject_collection.py <repository folder>
"""

import sys
import tomllib
from pathlib import Path

import weaviate
from openai import OpenAI
from weaviate.classes.config import Configure, DataType, Property, Tokenization, VectorDistances
from weaviate.util import generate_uuid5

from rag_advanced.settings import load_secrets

COLLECTION = "NovaOpsSubject"
VECTOR_NAME = "subject"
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

base_dir = Path(sys.argv[1])
model = tomllib.loads((base_dir / "settings.toml").read_text())["embedding"]["model"]
load_secrets(base_dir)
openai_client = OpenAI()

client = weaviate.connect_to_local()
try:
    if client.collections.exists(COLLECTION):
        print(f"{COLLECTION} already exists; nothing changed")
        sys.exit(1)
    client.collections.create(
        name=COLLECTION,
        properties=[
            Property(name="name", data_type=DataType.TEXT, tokenization=Tokenization.FIELD),
            Property(name="description", data_type=DataType.TEXT),
        ],
        vector_config=Configure.Vectors.self_provided(
            name=VECTOR_NAME,
            vector_index_config=Configure.VectorIndex.flat(distance_metric=VectorDistances.COSINE),
        ),
    )
    collection = client.collections.get(COLLECTION)
    for name, description in DESCRIPTIONS.items():
        text = f"{name.replace('_', ' ')}: {description}"
        vector = openai_client.embeddings.create(model=model, input=[text]).data[0].embedding
        collection.data.insert(
            properties={"name": name, "description": description},
            uuid=generate_uuid5(name),
            vector={VECTOR_NAME: vector},
        )
        print(f"inserted {name}: {len(vector)} dimensions")

    count = collection.aggregate.over_all(total_count=True).total_count
    index_type = collection.config.get().vector_config[VECTOR_NAME].vector_index_config
    print(f"\n{COLLECTION}: {count} objects; vector index {type(index_type).__name__}")
    probe = collection.query.fetch_object_by_id(generate_uuid5("pay_and_benefits"), include_vector=True)
    nearest = collection.query.near_vector(
        near_vector=probe.vector[VECTOR_NAME], target_vector=VECTOR_NAME, limit=3, return_properties=["name"]
    )
    print("check: nearest to pay_and_benefits -> " + ", ".join(item.properties["name"] for item in nearest.objects))
finally:
    client.close()
