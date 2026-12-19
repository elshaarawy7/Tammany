import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from merge_medical_qa import ALLOWED_SOURCES, merge_medical_qa


def _record(record_id: str, source: str, question: str, content: str) -> dict[str, str]:
    return {
        "id": record_id,
        "language": "en",
        "specialty": "misclassified specialty",
        "urgency_level": "misclassified urgency",
        "question": question,
        "content": content,
        "source_name": source,
        "source_url": f"https://example.org/{record_id}",
    }


def test_merge_filters_sources_maps_schema_and_preserves_backup(tmp_path: Path):
    corpus = tmp_path / "documents.jsonl"
    backup = tmp_path / "documents.core_backup.jsonl"
    original = {
        "doc_id": "who_burns",
        "title": "Burns",
        "url": "https://example.org/burns",
        "source_org": "WHO",
        "language": "en",
        "category": "first_aid",
        "text": "Burns information",
        "fetched_at": "2026-12-17T00:00:00+00:00",
        "content_sha256": hashlib.sha256(b"Burns information").hexdigest(),
    }
    corpus.write_text(json.dumps(original) + "\n", encoding="utf-8")
    original_bytes = corpus.read_bytes()
    source = tmp_path / "medical_qa_clean.json"
    source.write_text(
        json.dumps(
            [
                _record("QA_00001", "CDC", "Question one?", "Answer one."),
                _record("QA_00002", "GARD", "Rare question?", "Rare answer."),
                _record("QA_00003", "NIDDK", "Question two?", "Answer two."),
            ]
        ),
        encoding="utf-8",
    )

    original_count, added_count, samples = merge_medical_qa(
        input_path=source, corpus_path=corpus, backup_path=backup, limit=1
    )
    rows = [json.loads(line) for line in corpus.read_text(encoding="utf-8").splitlines()]

    assert original_count == 1
    assert added_count == 1
    assert len(rows) == 2
    assert rows[0] == original
    assert backup.read_bytes() == original_bytes
    assert list(rows[1]) == list(original)
    assert rows[1]["doc_id"] == "medquad_QA_00001"
    assert rows[1]["title"] == "Question one?"
    assert rows[1]["text"] == "## Question one?\n\nAnswer one."
    assert rows[1]["source_org"] == "CDC"
    assert rows[1]["language"] == "en"
    assert rows[1]["category"] == "symptoms"
    assert len(rows[1]["content_sha256"]) == 64
    assert rows[1]["fetched_at"].endswith("+00:00")
    assert samples == [rows[1]]


def test_merge_is_idempotent_and_deduplicates_by_hash(tmp_path: Path):
    corpus = tmp_path / "documents.jsonl"
    backup = tmp_path / "documents.core_backup.jsonl"
    corpus.write_text("", encoding="utf-8")
    source = tmp_path / "medical_qa_clean.json"
    source.write_text(
        json.dumps(
            [
                _record("QA_00001", "CDC", "Same question?", "Same answer."),
                _record("QA_00002", "NHLBI", "Same question?", "Same answer."),
                _record("QA_00003", "NINDS", "Another question?", "Another answer."),
            ]
        ),
        encoding="utf-8",
    )

    first = merge_medical_qa(
        input_path=source, corpus_path=corpus, backup_path=backup, limit=3
    )
    backup_bytes = backup.read_bytes()
    second = merge_medical_qa(
        input_path=source, corpus_path=corpus, backup_path=backup, limit=3
    )
    rows = [json.loads(line) for line in corpus.read_text(encoding="utf-8").splitlines()]

    assert ALLOWED_SOURCES == {"MPlusHealthTopics", "CDC", "NIDDK", "NHLBI", "NINDS"}
    assert first[1] == 2
    assert second[1] == 0
    assert [row["doc_id"] for row in rows] == ["medquad_QA_00001", "medquad_QA_00003"]
    assert backup.read_bytes() == backup_bytes
