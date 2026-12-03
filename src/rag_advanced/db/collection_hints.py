"""What the commands say to run for a collection that is missing, differing from the definition of its kind,
empty, or left incomplete by a failed write.

The one owner of these hints (stage 4 design D3, stage 5 design D7) and of the
migrate and ingest commands they name: `migrate <kind>`, `ingest` and its
collector, `doctor <kind>`, query and the eval take them from here. A command
names the subcommand of the collection's kind, and a collection other than
the production one of its kind by name, because `make migrate` and the
commands without `--weaviate-collection` work on the production collection.
"""

from rag_advanced.db.collection_definition import CollectionKind

# What --recreate deletes, and what the person does after it, for a collection of each kind.
_RECREATE_CONSEQUENCES = {
    CollectionKind.CHUNKS: "deletes the collection with all its chunks and creates it anew; ingest has to run again after it.",
    CollectionKind.SUBJECTS: "deletes the collection with all its subjects and creates it anew, empty.",
}


def missing_collection_hint(kind: CollectionKind, collection_name: str, production_collection_name: str) -> str:
    """Return what to run for a missing collection of `kind`: `make migrate` for the production chunk collection,
    else migrate with the subcommand of the kind, and the collection's name when it is not the production one."""
    if collection_name == production_collection_name:
        if kind is CollectionKind.CHUNKS:
            return "Run: make migrate"
        return f"Run: {_migrate_command(kind, None)}"
    return f"Run: {_migrate_command(kind, collection_name)}"


def differing_collection_note(kind: CollectionKind, collection_name: str) -> str:
    """Return the note for a collection that differs from the definition of `kind`, naming the command that
    recreates it."""
    recreate_command = _migrate_command(kind, collection_name, recreate=True)
    return (
        "The setup does not change a differing collection; what to do is your decision. "
        f'"{recreate_command}", run by hand, {_RECREATE_CONSEQUENCES[kind]}'
    )


def empty_collection_hint(collection_name: str) -> str:
    """Return what to run for a collection that holds no chunk: ingest into it."""
    return f"Run: {_ingest_command(collection_name)}"


def incomplete_collection_hint(collection_name: str) -> str:
    """Return what to run after a failed write of ingest: the same ingest again."""
    return f'The collection may be incomplete; run "{_ingest_command(collection_name)}" again.'


def _migrate_command(kind: CollectionKind, collection_name: str | None, recreate: bool = False) -> str:
    """`uv run migrate <kind>`, then `--recreate` when asked, then `--weaviate-collection <name>` when a name is
    given."""
    words = ["uv run migrate", str(kind)]
    if recreate:
        words.append("--recreate")
    if collection_name is not None:
        words.append(f"--weaviate-collection {collection_name}")
    return " ".join(words)


def _ingest_command(collection_name: str) -> str:
    return f"uv run ingest --weaviate-collection {collection_name}"
