"""What the commands say to run for a collection that is missing, differing from the definition of its kind,
empty, holding objects already, or left incomplete by a failed write.

The one owner of these hints (stage 4 design D3, stage 5 design D7, stage 6
design D11) and of the migrate and ingest commands they name: `migrate <kind>`,
`ingest <kind>` and its collectors, `doctor <kind>`, query and the eval take
them from here. A command names the subcommand of the collection's kind, and a
collection other than the production one of its kind by name, because
`make migrate` and the commands without `--weaviate-collection` work on the
production collection. `ingest subjects` fills only an empty collection, so
its way back is the refill: `migrate subjects --recreate` first, then
`ingest subjects`.
"""

from rag_advanced.db.collection_definition import CollectionKind

# What --recreate deletes, and what the person does after it, for a collection of each kind.
_RECREATE_CONSEQUENCES = {
    CollectionKind.CHUNKS: (
        'deletes the collection with all its chunks and creates it anew; "{ingest_command}" has to run again after it.'
    ),
    CollectionKind.SUBJECTS: (
        'deletes the collection with all its subjects and creates it anew, empty; "{ingest_command}" fills it again.'
    ),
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
    recreates it and the ingest that fills it after."""
    recreate_command = _migrate_command(kind, collection_name, recreate=True)
    consequences = _RECREATE_CONSEQUENCES[kind].format(ingest_command=_ingest_command(kind, collection_name))
    return (
        "The setup does not change a differing collection; what to do is your decision. "
        f'"{recreate_command}", run by hand, {consequences}'
    )


def empty_collection_hint(collection_name: str) -> str:
    """Return what to run for a chunk collection that holds no chunk: ingest chunks into it."""
    return f"Run: {_ingest_command(CollectionKind.CHUNKS, collection_name)}"


def non_empty_collection_hint(kind: CollectionKind, collection_name: str) -> str:
    """Return what to run for a collection of `kind` that already holds objects, which ingest does not fill: the
    refill."""
    return f"Run {_refill_commands(kind, collection_name)}."


def incomplete_collection_hint(kind: CollectionKind, collection_name: str) -> str:
    """Return what to run after a failed write of ingest: for chunks, the same ingest again, which replaces the
    chunks; for subjects, which ingest only inserts into an empty collection, the refill."""
    if kind is CollectionKind.CHUNKS:
        return f'The collection may be incomplete; run "{_ingest_command(kind, collection_name)}" again.'
    return f"The collection may be incomplete; run {_refill_commands(kind, collection_name)}."


def _migrate_command(kind: CollectionKind, collection_name: str | None, recreate: bool = False) -> str:
    """`uv run migrate <kind>`, then `--recreate` when asked, then `--weaviate-collection <name>` when a name is
    given."""
    words = ["uv run migrate", str(kind)]
    if recreate:
        words.append("--recreate")
    if collection_name is not None:
        words.append(f"--weaviate-collection {collection_name}")
    return " ".join(words)


def _ingest_command(kind: CollectionKind, collection_name: str) -> str:
    return f"uv run ingest {kind} --weaviate-collection {collection_name}"


def _refill_commands(kind: CollectionKind, collection_name: str) -> str:
    """The refill of a collection: recreate it empty, then ingest into it."""
    recreate_command = _migrate_command(kind, collection_name, recreate=True)
    return f'"{recreate_command}" first, then "{_ingest_command(kind, collection_name)}"'
