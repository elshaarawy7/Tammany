"""Merge general-health MedQuAD records into the curated medical KB corpus."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
from typing import Any


SCRIPT_DIR = Path(__file__).resolve().parent
DATA_DIR = SCRIPT_DIR.parent / "data"
DEFAULT_INPUT_PATH = DATA_DIR / "raw" / "medical_qa_clean.json"
LEGACY_INPUT_PATH = DATA_DIR / "medical_kb" / "medical_qa_clean.json"
DEFAULT_CORPUS_PATH = DATA_DIR / "medical_kb" / "documents.jsonl"
DEFAULT_BACKUP_PATH = DATA_DIR / "medical_kb" / "documents.core_backup.jsonl"
ALLOWED_SOURCES = {"MPlusHealthTopics", "CDC", "NIDDK", "NHLBI", "NINDS"}


def compute_sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def resolve_input_path(input_path: Path | None = None) -> Path:
    if input_path is not None:
        return input_path
    if DEFAULT_INPUT_PATH.exists() or not LEGACY_INPUT_PATH.exists():
        return DEFAULT_INPUT_PATH
    return LEGACY_INPUT_PATH


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    documents: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON in {path} at line {line_number}: {exc}") from exc
            if not isinstance(row, dict):
                raise ValueError(f"Expected a JSON object in {path} at line {line_number}")
            documents.append(row)
    return documents


def make_document(record: dict[str, Any], index: int) -> dict[str, str]:
    try:
        source_name = record["source_name"]
        question = record["question"]
        content = record["content"]
        source_url = record["source_url"]
    except KeyError as exc:
        raise ValueError(f"Eligible Q&A record {index} is missing {exc.args[0]!r}") from exc

    record_id = record.get("id") or f"QA_{index:05d}"
    text = f"## {question.strip()}\n\n{content.strip()}"
    return {
        "doc_id": f"medquad_{record_id}",
        "title": question.strip(),
        "url": source_url,
        "source_org": source_name,
        "language": "en",
        "category": "symptoms",
        "text": text,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "content_sha256": compute_sha256(text),
    }


def merge_medical_qa(
    *,
    input_path: Path,
    corpus_path: Path = DEFAULT_CORPUS_PATH,
    backup_path: Path = DEFAULT_BACKUP_PATH,
    limit: int | None = None,
) -> tuple[int, int, list[dict[str, str]]]:
    if limit is not None and limit < 1:
        raise ValueError("--limit must be greater than zero")
    if not corpus_path.exists():
        raise FileNotFoundError(f"Existing medical KB corpus not found: {corpus_path}")

    backup_path.parent.mkdir(parents=True, exist_ok=True)
    if not backup_path.exists():
        shutil.copy2(corpus_path, backup_path)

    original_documents = read_jsonl(corpus_path)
    with input_path.open(encoding="utf-8") as handle:
        records = json.load(handle)
    if not isinstance(records, list):
        raise ValueError(f"Expected a JSON array in {input_path}")

    existing_ids = {row["doc_id"] for row in original_documents}
    existing_hashes = {
        row.get("content_sha256") or compute_sha256(row["text"])
        for row in original_documents
    }
    additions: list[dict[str, str]] = []
    samples: list[dict[str, str]] = []
    selected_count = 0

    for index, record in enumerate(records, 1):
        if not isinstance(record, dict) or record.get("source_name") not in ALLOWED_SOURCES:
            continue
        if limit is not None and selected_count >= limit:
            break
        selected_count += 1
        document = make_document(record, index)
        if document["doc_id"] in existing_ids or document["content_sha256"] in existing_hashes:
            continue
        existing_ids.add(document["doc_id"])
        existing_hashes.add(document["content_sha256"])
        additions.append(document)
        if len(samples) < 2:
            samples.append(document)

    corpus_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=corpus_path.parent, delete=False
        ) as handle:
            temporary_path = Path(handle.name)
            for document in [*original_documents, *additions]:
                handle.write(json.dumps(document, ensure_ascii=False) + "\n")
        os.replace(temporary_path, corpus_path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()

    return len(original_documents), len(additions), samples


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Merge general-health MedQuAD records into the medical KB JSONL corpus"
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=None,
        help="Source JSON file (defaults to data/raw/medical_qa_clean.json)",
    )
    parser.add_argument("--limit", type=int, default=None, help="Maximum eligible records to process")
    args = parser.parse_args()

    input_path = resolve_input_path(args.input)
    original_count, added_count, samples = merge_medical_qa(
        input_path=input_path,
        limit=args.limit,
    )
    print(f"Input: {input_path}")
    print(f"Original count: {original_count}")
    print(f"Added count: {added_count}")
    print(f"Total count: {original_count + added_count}")
    print("Sample merged records:")
    for sample in samples:
        print(json.dumps(sample, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
