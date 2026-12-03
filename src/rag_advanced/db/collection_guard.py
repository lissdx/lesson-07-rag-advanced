"""The guard of the collections: what a command must be given and asked before it writes a collection.

`ingest` and `migrate <kind> --recreate` write or delete a collection, so they
need its name given with `--weaviate-collection`; and before they change a
production collection, one that [weaviate.collections] names, they ask
whether the person is sure (stage 4 design D3, D11; stage 5 design D6).
"""

import sys
from collections.abc import Mapping
from typing import Any

from rag_advanced.db.collection_definition import CollectionKind, collection_name_of, collection_parameter_name
from rag_advanced.settings import Weaviate

PRODUCTION_COLLECTION_QUESTION = "This is the production collection {collection_name}. Are you sure? (yes/no)"
NOT_CONFIRMED = "not confirmed; nothing was changed"  # what a command prints when the answer is not yes


class CollectionNotNamedError(Exception):
    """ingest or migrate --recreate was not given --weaviate-collection."""

    def __init__(self) -> None:
        super().__init__("--weaviate-collection is required: name the collection to write")


def require_collection_name(given_parameters: Mapping[str, Any], kind: CollectionKind) -> str:
    """Return the collection of `kind` given with --weaviate-collection; raise CollectionNotNamedError without it."""
    parameter_name = collection_parameter_name(kind)
    if parameter_name not in given_parameters:
        raise CollectionNotNamedError()
    return given_parameters[parameter_name]


def confirm_collection_write(production_weaviate_settings: Weaviate, collection_name: str) -> bool:
    """Return whether the command may change `collection_name`.

    `production_weaviate_settings` is [weaviate] as settings.toml gives it,
    before any parameter is applied; every collection it names, of any kind,
    is a production collection. Another collection needs no answer. For a
    production collection the question goes to standard error and one line is
    read from standard input; only `yes`, spaces around it stripped, goes on.
    Without a terminal to answer, nothing is asked and the answer is no.
    """
    production_collection_names = {collection_name_of(production_weaviate_settings, kind) for kind in CollectionKind}
    if collection_name not in production_collection_names:
        return True
    if not sys.stdin.isatty():
        print(
            f"{collection_name} is a production collection, and there is no terminal to answer whether you are sure",
            file=sys.stderr,
        )
        return False
    print(PRODUCTION_COLLECTION_QUESTION.format(collection_name=collection_name), file=sys.stderr, flush=True)
    return sys.stdin.readline().strip() == "yes"
