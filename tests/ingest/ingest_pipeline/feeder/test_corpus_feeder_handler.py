"""Tests of the feeder of ingest, which reads the documents of the corpora."""

from datetime import date
from pathlib import Path

import pytest

from rag_advanced.db.collection_definition import Audience
from rag_advanced.ingest.ingest_pipeline.feeder.corpus_feeder_handler import CorpusFeederHandler, DocumentFormatError
from rag_advanced.settings import IngestDefaults

REPOSITORY_ROOT = Path(__file__).parents[4]

VALID_FRONTMATTER = ["last_updated: 2024-08-05", "corpus: {corpus}", "audience: {audience}"]


def write_document(
    source_folder: Path,
    corpus: str,
    file_name: str,
    body: str = "# Title\n\nSome text of the document.\n",
    frontmatter: list[str] | None = None,
    audience: str = "all",
) -> Path:
    lines = frontmatter if frontmatter is not None else VALID_FRONTMATTER
    header = "\n".join(line.format(corpus=corpus, audience=audience) for line in lines)
    path = source_folder / corpus / file_name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\n{header}\n---\n\n{body}", encoding="utf-8")
    return path


def feeder_for(source_folder: Path) -> CorpusFeederHandler:
    return CorpusFeederHandler(
        IngestDefaults(
            source=source_folder,
            subjects_source=source_folder / "subjects.json",
            strategy="fixed_size",
            tagging_sector=0.04,
            tagging_min_subjects=3,
        )
    )


def test_corpus_feeder_handler_produce_returns_one_message_per_document_in_the_order_of_sources(tmp_path):
    write_document(tmp_path, "manager_playbook", "promotion.md", audience="manager")
    write_document(tmp_path, "handbook", "severance.md")
    write_document(tmp_path, "handbook", "benefits.md")
    sources = [message.metadata.source for message in feeder_for(tmp_path).produce()]
    assert sources == ["handbook/benefits.md", "handbook/severance.md", "manager_playbook/promotion.md"]


def test_corpus_feeder_handler_produce_returns_the_metadata_of_the_frontmatter(tmp_path):
    write_document(tmp_path, "manager_playbook", "promotion.md", audience="manager")
    [message] = feeder_for(tmp_path).produce()
    assert message.metadata.source == "manager_playbook/promotion.md"
    assert message.metadata.corpus == "manager_playbook"
    assert message.metadata.audience is Audience.MANAGER
    assert message.metadata.last_updated == date(2024, 8, 5)


def test_corpus_feeder_handler_produce_returns_the_text_without_the_frontmatter(tmp_path):
    write_document(tmp_path, "handbook", "severance.md", body="# Severance\n\nSeverance depends on tenure.\n")
    [message] = feeder_for(tmp_path).produce()
    assert message.text == "# Severance\n\nSeverance depends on tenure.\n"


def test_corpus_feeder_handler_produce_keeps_the_file_name_as_it_is(tmp_path):
    write_document(tmp_path, "handbook", "stateFMLA.md")
    [message] = feeder_for(tmp_path).produce()
    assert message.metadata.source == "handbook/stateFMLA.md"


def test_corpus_feeder_handler_produce_skips_files_directly_under_the_source_folder(tmp_path):
    write_document(tmp_path, "handbook", "severance.md")
    (tmp_path / "notes.md").write_text("---\nlast_updated: 2024-08-05\n---\n\nNot a corpus document.\n")
    sources = [message.metadata.source for message in feeder_for(tmp_path).produce()]
    assert sources == ["handbook/severance.md"]


def test_corpus_feeder_handler_produce_skips_files_that_are_not_markdown(tmp_path):
    write_document(tmp_path, "handbook", "severance.md")
    (tmp_path / "handbook" / "notes.txt").write_text("not a document")
    sources = [message.metadata.source for message in feeder_for(tmp_path).produce()]
    assert sources == ["handbook/severance.md"]


@pytest.mark.parametrize(
    ("content", "line"),
    [
        ("# Severance\n\nNo frontmatter at all.\n", "handbook/broken.md: no frontmatter"),
        ("---\nlast_updated: 2024-08-05\ncorpus: handbook\naudience: all\n\nNo closing line.\n", "handbook/broken.md: no frontmatter"),
        (
            "---\nlast_updated: 2024-08-05\ncorpus handbook\naudience: all\n---\n\nText.\n",
            # The key of the broken line counts as missing too: every problem is reported.
            'handbook/broken.md: frontmatter line 3 is not "key: value"\n'
            "handbook/broken.md: frontmatter has no 'corpus'",
        ),
        ("---\nlast_updated: 2024-08-05\ncorpus: handbook\n---\n\nText.\n", "handbook/broken.md: frontmatter has no 'audience'"),
        (
            "---\nlast_updated: 2024-08-05\ncorpus: handbook\naudience: all\ntitle: Broken\n---\n\nText.\n",
            "handbook/broken.md: frontmatter key 'title' is not allowed",
        ),
        (
            "---\nlast_updated: 2024-13-05\ncorpus: handbook\naudience: all\n---\n\nText.\n",
            "handbook/broken.md: last_updated '2024-13-05' is not a date YYYY-MM-DD",
        ),
        (
            "---\nlast_updated: 20240805\ncorpus: handbook\naudience: all\n---\n\nText.\n",
            "handbook/broken.md: last_updated '20240805' is not a date YYYY-MM-DD",
        ),
        (
            "---\nlast_updated: 2024-08-05\ncorpus: manager_playbook\naudience: all\n---\n\nText.\n",
            "handbook/broken.md: corpus 'manager_playbook' is not the folder 'handbook'",
        ),
        (
            "---\nlast_updated: 2024-08-05\ncorpus: handbook\naudience: everyone\n---\n\nText.\n",
            "handbook/broken.md: audience 'everyone' is not one of all, manager",
        ),
        ("---\nlast_updated: 2024-08-05\ncorpus: handbook\naudience: all\n---\n\n  \n", "handbook/broken.md: no text after the frontmatter"),
    ],
)
def test_corpus_feeder_handler_produce_raises_document_format_error_for_a_broken_document(tmp_path, content, line):
    (tmp_path / "handbook").mkdir()
    (tmp_path / "handbook" / "broken.md").write_text(content, encoding="utf-8")
    with pytest.raises(DocumentFormatError) as caught:
        list(feeder_for(tmp_path).produce())
    assert str(caught.value) == line


def test_corpus_feeder_handler_produce_reports_every_problem_in_one_error(tmp_path):
    write_document(tmp_path, "handbook", "a.md", frontmatter=["last_updated: 2024-08-05", "corpus: {corpus}"])
    write_document(tmp_path, "handbook", "b.md", audience="everyone")
    with pytest.raises(DocumentFormatError) as caught:
        list(feeder_for(tmp_path).produce())
    assert str(caught.value) == (
        "handbook/a.md: frontmatter has no 'audience'\n"
        "handbook/b.md: audience 'everyone' is not one of all, manager"
    )


def test_corpus_feeder_handler_produce_yields_nothing_when_a_document_is_broken(tmp_path):
    write_document(tmp_path, "handbook", "a-valid.md")
    write_document(tmp_path, "handbook", "b-broken.md", audience="everyone")
    produced = feeder_for(tmp_path).produce()
    with pytest.raises(DocumentFormatError):
        next(produced)


def test_corpus_feeder_handler_produce_raises_document_format_error_without_documents(tmp_path):
    (tmp_path / "handbook").mkdir()
    with pytest.raises(DocumentFormatError) as caught:
        list(feeder_for(tmp_path).produce())
    assert str(caught.value) == f"{tmp_path}: no document found"


def test_corpus_feeder_handler_produce_reads_the_real_corpora():
    messages = list(feeder_for(REPOSITORY_ROOT / "data").produce())
    audiences = [message.metadata.audience for message in messages]
    assert len(messages) == 32
    assert audiences.count(Audience.ALL) == 15
    assert audiences.count(Audience.MANAGER) == 17
    assert all(message.metadata.source.startswith(f"{message.metadata.corpus}/") for message in messages)
    assert all(not message.text.startswith("---") for message in messages)
