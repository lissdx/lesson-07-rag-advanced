"""The subject collection: the schema of `WeaviateDatabase` and the operations on subjects.

`SubjectDatabase` works on the run's subject collection, the one `subjects` of
[weaviate.collections] names, through the one client that `WeaviateDatabase`
opens. It inserts and counts subjects, with the insert and the count of
`WeaviateDatabase`, and searches them by vector for the vector tagging of
`ingest chunks` (stage 7 design D6); it never deletes or replaces one, so
filling a collection again is `migrate subjects --recreate` first (stage 6
design D1). Its operations take and return values of the project; no object of
weaviate-client leaves the package `db/`.
"""

from collections.abc import Sequence
from dataclasses import fields

from weaviate.classes.data import DataObject
from weaviate.classes.query import MetadataQuery
from weaviate.util import generate_uuid5

from rag_advanced.db.collection_definition import (
    SUBJECT_COLLECTION_DEFINITION,
    CollectionKind,
    FoundSubject,
    SubjectRecord,
)
from rag_advanced.db.weaviate_database import WeaviateDatabase
from rag_advanced.settings import Weaviate

# The one vector of the definition, under which a subject's vector is written.
_VECTOR_NAME = SUBJECT_COLLECTION_DEFINITION.vectors[0].name


class SubjectsRefusedError(Exception):
    """Weaviate refused one or more subjects of an insert."""

    def __init__(self, refused_count: int, subject_count: int, first_reason: str) -> None:
        super().__init__(
            f"Weaviate refused {refused_count} of {subject_count} subjects; the first reason: {first_reason}"
        )
        self.refused_count = refused_count
        self.first_reason = first_reason


class SubjectDatabase(WeaviateDatabase):
    """The subject collection in Weaviate: the schema operations of WeaviateDatabase and the operations on subjects.

    It inserts and counts; it never deletes or replaces a subject. Used as a
    context manager, as WeaviateDatabase is.
    """

    def __init__(self, weaviate_settings: Weaviate) -> None:
        super().__init__(weaviate_settings, CollectionKind.SUBJECTS)

    def insert_subjects(self, subjects: Sequence[SubjectRecord]) -> None:
        """Insert `subjects` into the collection; raise SubjectsRefusedError when Weaviate refuses any."""
        if not subjects:
            return
        refusal = self._insert_objects([_data_object_of(subject) for subject in subjects])
        if refusal is not None:
            raise SubjectsRefusedError(refusal.refused_count, len(subjects), refusal.first_reason)

    def count_subjects(self) -> int:
        """Return the number of subjects the collection holds."""
        return self._count_objects()

    def search_by_vector(self, vector: Sequence[float], limit: int) -> list[FoundSubject]:
        """Return up to `limit` subjects, the nearest to `vector` first, each with its cosine similarity to it."""
        client = self._opened_client()
        with self._search_errors():
            collection = client.collections.use(self.collection_name)
            result = collection.query.near_vector(
                near_vector=list(vector),
                target_vector=_VECTOR_NAME,
                limit=limit,
                return_properties=["name"],
                return_metadata=MetadataQuery(distance=True),
            )
        # The definition's distance is cosine, so 1 - distance is the cosine similarity.
        return [FoundSubject(item.properties["name"], 1.0 - item.metadata.distance) for item in result.objects]


def _data_object_of(subject: SubjectRecord) -> DataObject:
    """The object Weaviate stores for a subject: every field of SubjectRecord but the vector as a property. Its id is
    derived from its name, as in the NovaOpsSubject of the experiments, so a subject has the same id after every
    refill."""
    properties = {field.name: getattr(subject, field.name) for field in fields(subject) if field.name != "vector"}
    return DataObject(
        properties=properties, uuid=generate_uuid5(subject.name), vector={_VECTOR_NAME: list(subject.vector)}
    )
