"""Read only, no model call: for each chunk of one document, the subjects nearest to its own stored vector.

    uv --directory <repo> run python chunk_own_subjects.py <chunk collection> <source> [<phrase>]

Prints, per chunk (optionally only those whose text holds <phrase>), the document's subjects it carries,
the first words of its text, and the three subjects nearest to the chunk's own vector.
"""

import sys

import weaviate
from weaviate.classes.query import Filter, MetadataQuery

collection_name, source = sys.argv[1], sys.argv[2]
phrase = sys.argv[3].lower() if len(sys.argv) > 3 else None
client = weaviate.connect_to_local()
try:
    chunks = client.collections.use(collection_name)
    subjects = client.collections.use("NovaOpsSubject")
    result = chunks.query.fetch_objects(
        filters=Filter.by_property("source").equal(source),
        include_vector=True,
        return_properties=["text", "subjects"],
        limit=100,
    )
    for item in result.objects:
        text = item.properties["text"]
        if phrase and phrase not in text.lower():
            continue
        found = subjects.query.near_vector(
            near_vector=item.vector["default"],
            target_vector="subject",
            limit=3,
            return_properties=["name"],
            return_metadata=MetadataQuery(distance=True),
        )
        nearest = ", ".join(f"{o.properties['name']} {1 - o.metadata.distance:.2f}" for o in found.objects)
        print(f"- carries {item.properties['subjects']}")
        print(f"  text    {' '.join(text.split())[:110]}")
        print(f"  nearest {nearest}")
finally:
    client.close()
