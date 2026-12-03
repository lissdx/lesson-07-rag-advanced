"""Read only, no model call: when were the reachable and the unreachable chunks written?

Groups the chunks by whether 5 full searches reach them, and prints the creation and update
times of each group, by minute.

    uv run python unreachable_times.py <collection>
"""

import sys
from collections import Counter

import weaviate
from weaviate.classes.query import MetadataQuery

from rag_advanced.db.collection_definition import CHUNK_COLLECTION_DEFINITION

vector_name = CHUNK_COLLECTION_DEFINITION.vectors[0].name
client = weaviate.connect_to_local()
try:
    collection = client.collections.get(sys.argv[1])
    stored = {}
    times = {}
    for item in collection.iterator(
        include_vector=True,
        return_properties=["source"],
        return_metadata=MetadataQuery(creation_time=True, last_update_time=True),
    ):
        stored[item.uuid] = item.vector[vector_name]
        times[item.uuid] = (
            item.metadata.creation_time.strftime("%Y-%m-%d %H:%M"),
            item.metadata.last_update_time.strftime("%Y-%m-%d %H:%M"),
        )
    reached = set()
    for probe in list(stored)[:: max(1, len(stored) // 5)][:5]:
        result = collection.query.near_vector(
            near_vector=stored[probe], target_vector=vector_name, limit=len(stored), return_properties=[]
        )
        reached.update(item.uuid for item in result.objects)
    for label, group in (("reached", reached), ("never reached", set(stored) - reached)):
        print(f"== {label}: {len(group)}")
        for (created, updated), count in sorted(Counter(times[uuid] for uuid in group).items()):
            print(f"    created {created}  updated {updated}: {count}")
finally:
    client.close()
