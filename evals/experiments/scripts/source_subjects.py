"""Read only: the subjects of every chunk of the given sources, in the given collections of the local Weaviate.

    python source_subjects.py <collection>,<collection> <source> <source> ...
"""

import sys
from collections import Counter

import weaviate
from weaviate.classes.query import Filter

collection_names = sys.argv[1].split(",")
sources = sys.argv[2:]
client = weaviate.connect_to_local()
try:
    for collection_name in collection_names:
        collection = client.collections.get(collection_name)
        print(f"== {collection_name}")
        for source in sources:
            response = collection.query.fetch_objects(
                filters=Filter.by_property("source").equal(source),
                limit=100,
                return_properties=["source", "subjects"],
            )
            counter = Counter()
            for item in response.objects:
                counter[", ".join(sorted(item.properties.get("subjects") or [])) or "(none)"] += 1
            print(f"{source}: {len(response.objects)} chunks")
            for subjects, count in counter.most_common():
                print(f"    {count} x {subjects}")
finally:
    client.close()
