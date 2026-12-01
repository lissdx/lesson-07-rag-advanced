"""The command migrate: creates a missing chunk collection, leaves a matching one, never changes a differing one.

    uv run migrate              # run by make setup and make migrate
    uv run migrate --recreate   # run by hand only: deletes the collection with all its chunks

It needs no secret and calls no model.
"""

import argparse
import sys
import tomllib

from pydantic import ValidationError

from rag_advanced.db.chunk_database import ChunkDatabase, DatabaseUnavailableError
from rag_advanced.db.collection_definition import CollectionStateKind
from rag_advanced.settings import load_settings

RECREATE_NOTE = (
    "The setup does not change a differing collection; what to do is your decision. "
    '"uv run migrate --recreate", run by hand, deletes the collection with all its chunks '
    "and creates it anew; ingest has to run again after it."
)


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="migrate",
        description="Create the chunk collection in Weaviate from its definition when it is missing.",
    )
    parser.add_argument(
        "--recreate",
        action="store_true",
        help="delete the collection with all its chunks and create it anew; run by hand only",
    )
    arguments = parser.parse_args()
    try:
        settings = load_settings()
    except (FileNotFoundError, tomllib.TOMLDecodeError, ValidationError) as error:
        print(f"settings: {error}", file=sys.stderr)
        return 1
    try:
        with ChunkDatabase(settings.weaviate) as database:
            return migrate_collection(database, arguments.recreate)
    except DatabaseUnavailableError as error:
        print(f"{error}\nRun: make weaviate-up", file=sys.stderr)
        return 1


def migrate_collection(database: ChunkDatabase, recreate: bool) -> int:
    """Act on the collection state; return the exit code."""
    state = database.check_collection()
    name = state.collection_name
    if recreate:
        if state.kind is not CollectionStateKind.MISSING:
            database.delete_collection()
            print(f"deleted collection {name}")
        database.create_collection()
        print(f"created collection {name}")
        return 0
    match state.kind:
        case CollectionStateKind.MISSING:
            database.create_collection()
            print(f"created collection {name}")
            return 0
        case CollectionStateKind.MATCHING:
            print(f"collection {name} matches the definition; nothing to do")
            return 0
        case CollectionStateKind.DIFFERING:
            print(f"{state.message}\n{RECREATE_NOTE}", file=sys.stderr)
            return 1
