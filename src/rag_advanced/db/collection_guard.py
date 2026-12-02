"""The guard of the collections: what a command must be given and asked before it writes a collection.

`ingest` and `migrate --recreate` write or delete a collection, so they need
its name given with `--weaviate-collection`; and before they change the
production collection, the one `collection` of [weaviate] names, they ask
whether the person is sure (design D3, D11).
"""

import sys
from collections.abc import Mapping
from typing import Any

PRODUCTION_COLLECTION_QUESTION = "This is the production collection {collection_name}. Are you sure? (yes/no)"
NOT_CONFIRMED = "not confirmed; nothing was changed"  # what a command prints when the answer is not yes
_COLLECTION_PARAMETER_NAME = "weaviate_collection"


class CollectionNotNamedError(Exception):
    """ingest or migrate --recreate was not given --weaviate-collection."""

    def __init__(self) -> None:
        super().__init__("--weaviate-collection is required: name the collection to write")


def require_collection_name(given_parameters: Mapping[str, Any]) -> str:
    """Return the collection given with --weaviate-collection; raise CollectionNotNamedError without it."""
    if _COLLECTION_PARAMETER_NAME not in given_parameters:
        raise CollectionNotNamedError()
    return given_parameters[_COLLECTION_PARAMETER_NAME]


def confirm_collection_write(collection_name: str, production_collection_name: str) -> bool:
    """Return whether the command may change `collection_name`.

    Another collection than the production one needs no answer. For the
    production collection the question goes to standard error and one line is
    read from standard input; only `yes`, spaces around it stripped, goes on.
    Without a terminal to answer, nothing is asked and the answer is no.
    """
    if collection_name != production_collection_name:
        return True
    if not sys.stdin.isatty():
        print(
            f"{collection_name} is the production collection, and there is no terminal to answer whether you are sure",
            file=sys.stderr,
        )
        return False
    print(PRODUCTION_COLLECTION_QUESTION.format(collection_name=collection_name), file=sys.stderr, flush=True)
    return sys.stdin.readline().strip() == "yes"
