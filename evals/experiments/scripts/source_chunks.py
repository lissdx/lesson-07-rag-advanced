"""Read only: audience, vector presence and the start of each chunk of one source, in the given collections.

    python source_chunks.py <collection>,<collection> <source>
"""

import sys

import weaviate
from weaviate.classes.query import Filter

from rag_advanced.db.collection_definition import CHUNK_COLLECTION_DEFINITION

vector_name = CHUNK_COLLECTION_DEFINITION.vectors[0].name
collection_names = sys.argv[1].split(",")
source = sys.argv[2]
client = weaviate.connect_to_local()
try:
    for collection_name in collection_names:
        collection = client.collections.get(collection_name)
        response = collection.query.fetch_objects(
            filters=Filter.by_property("source").equal(source),
            limit=100,
            return_properties=["audience", "text"],
            include_vector=True,
        )
        print(f"== {collection_name}: {len(response.objects)} chunks")
        for item in response.objects:
            vector = (item.vector or {}).get(vector_name)
            length = len(vector) if vector else 0
            text = " ".join(item.properties["text"].split())[:90]
            print(f"    audience={item.properties['audience']} vector={length} | {text}")
finally:
    client.close()
