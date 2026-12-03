"""Smoke test of VectorSubjectPlanning on a few questions: the subjects it plans, with their scores.

    uv run python try_vector_planning.py <repository folder> <question> [<question> ...]
"""

import sys
import tomllib
from pathlib import Path

import weaviate
from openai import OpenAI

from rag_advanced.settings import load_secrets
from vector_planning import VectorSubjectPlanning

base_dir = Path(sys.argv[1])
model = tomllib.loads((base_dir / "settings.toml").read_text())["embedding"]["model"]
load_secrets(base_dir)
client = weaviate.connect_to_local()
try:
    planner = VectorSubjectPlanning(OpenAI(), model, client)
    for question in sys.argv[2:]:
        scored = planner.scored(question)
        print(f"{question}\n    planned: {planner.plan(question, 9)}")
        print("    scores: " + ", ".join(f"{name.split('_')[0]} {score:.2f}" for score, name in scored[:4]))
finally:
    client.close()
