"""What the commands say to run for a collection that is missing, differing from the definition, empty, or
left incomplete by a failed write.

The one owner of these hints (design D3) and of the ingest command they name:
`migrate`, `ingest` and its collector, `doctor`, query and the eval take them
from here. A collection other than the production one is named in the command,
because `make migrate` and the commands without `--weaviate-collection` work on
the production collection.
"""


def missing_collection_hint(collection_name: str, production_collection_name: str) -> str:
    """Return what to run for a missing collection: `make migrate`, or migrate with the collection's name."""
    if collection_name == production_collection_name:
        return "Run: make migrate"
    return f"Run: uv run migrate --weaviate-collection {collection_name}"


def differing_collection_note(collection_name: str) -> str:
    """Return the note for a collection that differs from the definition, naming the command that recreates it."""
    return (
        "The setup does not change a differing collection; what to do is your decision. "
        f'"uv run migrate --recreate --weaviate-collection {collection_name}", run by hand, deletes the collection '
        "with all its chunks and creates it anew; ingest has to run again after it."
    )


def empty_collection_hint(collection_name: str) -> str:
    """Return what to run for a collection that holds no chunk: ingest into it."""
    return f"Run: {_ingest_command(collection_name)}"


def incomplete_collection_hint(collection_name: str) -> str:
    """Return what to run after a failed write of ingest: the same ingest again."""
    return f'The collection may be incomplete; run "{_ingest_command(collection_name)}" again.'


def _ingest_command(collection_name: str) -> str:
    return f"uv run ingest --weaviate-collection {collection_name}"
