"""The command migrate: creates a missing collection of a kind, leaves a matching one, never changes a differing one.

    uv run migrate chunks                                              # run by make setup and make migrate
    uv run migrate chunks --weaviate-collection <name>                 # another chunk collection, such as an experiment's
    uv run migrate subjects                                            # the production subject collection, created empty
    uv run migrate subjects --weaviate-collection <name>               # a test or experiment subject collection
    uv run migrate <kind> --recreate --weaviate-collection <name>      # run by hand only: deletes the collection

The subcommand names the kind, chunks or subjects, and so the definition the
collection is created from and compared with. Without --weaviate-collection
it works on the production collection of the kind, the one its key of
[weaviate.collections] names. --recreate needs the collection named, and for
a production collection of either kind it first asks whether you are sure. It
creates the schema only, needs no secret and calls no model.
"""

import argparse
import sys
import tomllib

from pydantic import ValidationError

from rag_advanced.db.collection_definition import (
    CollectionKind,
    CollectionStateKind,
    collection_name_of,
    collection_parameter_name,
)
from rag_advanced.db.collection_guard import (
    NOT_CONFIRMED,
    CollectionNotNamedError,
    confirm_collection_write,
    require_collection_name,
)
from rag_advanced.db.collection_hints import differing_collection_note
from rag_advanced.db.weaviate_database import DatabaseUnavailableError, WeaviateDatabase
from rag_advanced.settings import apply_parameters, load_settings

# What --recreate deletes in a collection of each kind, for its help text.
_RECREATE_DELETES = {CollectionKind.CHUNKS: "all its chunks", CollectionKind.SUBJECTS: "all its subjects"}


def main() -> int:
    arguments = _parse_arguments()
    kind = CollectionKind(arguments.pop("kind"))
    recreate = arguments.pop("recreate", False)
    if recreate:
        try:
            require_collection_name(arguments, kind)
        except CollectionNotNamedError as error:
            print(error, file=sys.stderr)
            return 1
    try:
        file_settings = load_settings()
        settings = apply_parameters(file_settings, "migrate", arguments)
    except (FileNotFoundError, tomllib.TOMLDecodeError, ValidationError) as error:
        print(f"settings: {error}", file=sys.stderr)
        return 1
    if recreate and not confirm_collection_write(file_settings.weaviate, collection_name_of(settings.weaviate, kind)):
        print(NOT_CONFIRMED, file=sys.stderr)
        return 1
    try:
        with WeaviateDatabase(settings.weaviate, kind) as database:
            return migrate_collection(database, recreate)
    except DatabaseUnavailableError as error:
        print(f"{error}\nRun: make weaviate-up", file=sys.stderr)
        return 1


def migrate_collection(database: WeaviateDatabase, recreate: bool) -> int:
    """Act on the state of the database's collection, checked against the definition of its kind; return the exit
    code."""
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
            print(f"{state.message}\n{differing_collection_note(database.kind, name)}", file=sys.stderr)
            return 1


def _parse_arguments() -> dict[str, object]:
    """The subcommand as `kind`, and the given parameters only: argparse leaves out the ones not given."""
    parser = argparse.ArgumentParser(
        prog="migrate",
        description="Create a collection of a kind in Weaviate from its definition when it is missing.",
        argument_default=argparse.SUPPRESS,
    )
    subparsers = parser.add_subparsers(dest="kind", required=True)
    for kind in CollectionKind:
        subparser = subparsers.add_parser(
            kind.value,
            help=f"a collection of {kind}",
            description=f"Create a collection of {kind} in Weaviate from its definition when it is missing.",
            argument_default=argparse.SUPPRESS,
        )
        subparser.add_argument(
            "--recreate",
            action="store_true",
            help=f"delete the collection with {_RECREATE_DELETES[kind]} and create it anew; run by hand only; "
            "needs --weaviate-collection",
        )
        subparser.add_argument(
            "--weaviate-collection",
            dest=collection_parameter_name(kind),
            metavar="NAME",
            help=f"the collection to work on ([weaviate.collections] {kind}); without it, the production collection",
        )
    return vars(parser.parse_args())
