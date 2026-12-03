"""Read only, no model call: save each source's subjects and chunk count of a collection to a JSON file.

    uv run python export_subjects.py <collection> <output file>
"""

import json
import sys
from collections import defaultdict
from pathlib import Path

import weaviate

client = weaviate.connect_to_local()
try:
    by_source = defaultdict(lambda: {"chunks": 0, "subjects": set()})
    for item in client.collections.get(sys.argv[1]).iterator(return_properties=["source", "subjects"]):
        entry = by_source[item.properties["source"]]
        entry["chunks"] += 1
        entry["subjects"].update(item.properties.get("subjects") or [])
finally:
    client.close()
result = {source: {"chunks": entry["chunks"], "subjects": sorted(entry["subjects"])} for source, entry in sorted(by_source.items())}
Path(sys.argv[2]).write_text(json.dumps(result, indent=2) + "\n")
print(f"{len(result)} sources, {sum(entry['chunks'] for entry in result.values())} chunks -> {sys.argv[2]}")
