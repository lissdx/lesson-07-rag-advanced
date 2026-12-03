"""The subject collection: the schema of `WeaviateDatabase` and the operations on subjects.

`SubjectDatabase` works on the run's subject collection, the one `subjects` of
[weaviate.collections] names, through the one client that `WeaviateDatabase`
opens. It inserts and counts subjects; it never deletes or replaces one, so
filling a collection again is `migrate subjects --recreate` first (stage 6
design D1). Its operations take and return values of the project; no object of
weaviate-client leaves the package `db/`.
"""

from collections.abc import Sequence
from dataclasses import fields

from weaviate.classes.data import DataObject
from weaviate.exceptions import WeaviateInsertManyAllFailedError
from weaviate.util import generate_uuid5

from rag_advanced.db.collection_definition import SUBJECT_COLLECTION_DEFINITION, CollectionKind, SubjectRecord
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
        client = self._opened_client()
        with self._rest_errors():
            collection = client.collections.use(self.collection_name)
            try:
                result = collection.data.insert_many([_data_object_of(subject) for subject in subjects])
            except WeaviateInsertManyAllFailedError as error:
                raise SubjectsRefusedError(len(subjects), len(subjects), error.message) from error
            if result.errors:
                first_error = result.errors[min(result.errors)]
                raise SubjectsRefusedError(len(result.errors), len(subjects), first_error.message)

    def count_subjects(self) -> int:
        """Return the number of subjects the collection holds."""
        client = self._opened_client()
        with self._rest_errors():
            collection = client.collections.use(self.collection_name)
            return collection.aggregate.over_all(total_count=True).total_count or 0


def _data_object_of(subject: SubjectRecord) -> DataObject:
    """The object Weaviate stores for a subject: every field of SubjectRecord but the vector as a property. Its id is
    derived from its name, as in the NovaOpsSubject of the experiments, so a subject has the same id after every
    refill."""
    properties = {field.name: getattr(subject, field.name) for field in fields(subject) if field.name != "vector"}
    return DataObject(
        properties=properties, uuid=generate_uuid5(subject.name), vector={_VECTOR_NAME: list(subject.vector)}
    )
