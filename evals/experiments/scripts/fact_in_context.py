"""Is a word of a missing key fact in the kept chunks, and in the answer? One results file.

    python fact_in_context.py <results file> <question id>=<word> [<question id>=<word> ...]
"""

import json
import sys
from pathlib import Path

data = json.loads(Path(sys.argv[1]).read_text())
questions = {question["id"]: question for question in data["questions"]}
for pair in sys.argv[2:]:
    question_id, word = pair.split("=", 1)
    question = questions[question_id]
    kept = question["reranking"]["kept"]
    in_kept = [chunk["source"].split("/")[-1] for chunk in kept if word.lower() in json.dumps(chunk).lower()]
    in_answer = word.lower() in question["answer"].lower()
    print(f"{question_id} '{word}': kept chunks {len(kept)}, in kept {in_kept or 'none'}, in answer {in_answer}")
