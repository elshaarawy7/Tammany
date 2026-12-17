from dataclasses import dataclass
import hashlib
import uuid


@dataclass(frozen=True)
class MedicalDocument:
    doc_id: str
    title: str
    url: str
    source_org: str
    language: str
    category: str
    text: str
    fetched_at: str
    content_sha256: str


@dataclass(frozen=True)
class DocumentChunk:
    point_id: str
    chunk_id: str
    doc_id: str
    chunk_index: int
    title: str
    section: str
    url: str
    source_org: str
    language: str
    category: str
    content_sha256: str
    text: str
    embed_text: str


def compute_sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def deterministic_point_id(chunk_id: str) -> str:
    """Create a stable Qdrant UUID string from a logical chunk_id."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, chunk_id))


def chunk_medical_document(
    doc: MedicalDocument,
    *,
    chunk_size: int = 850,
    chunk_overlap: int = 150,
    min_chunk_chars: int = 80,
) -> list[DocumentChunk]:
    """Split a cleaned medical document into section-aware overlapping chunks."""
    sections = _split_by_headings(doc.text, default_section=doc.title)
    raw_chunks: list[tuple[str, str]] = []

    for section_title, section_body in sections:
        paragraphs = [p.strip() for p in section_body.split("\n") if p.strip()]
        if not paragraphs:
            continue

        buffer = ""
        for para in paragraphs:
            # Handle ultra-long single paragraph cleanly.
            if len(para) > chunk_size:
                if buffer:
                    raw_chunks.append((section_title, buffer.strip()))
                    buffer = ""
                for slice_text in _split_long_paragraph(para, chunk_size, chunk_overlap):
                    raw_chunks.append((section_title, slice_text))
                continue

            candidate = f"{buffer}\n{para}".strip() if buffer else para
            if len(candidate) <= chunk_size:
                buffer = candidate
            else:
                if buffer:
                    raw_chunks.append((section_title, buffer.strip()))
                overlap_tail = buffer[-chunk_overlap:].strip() if buffer and chunk_overlap > 0 else ""
                # Align overlap at word boundary to avoid broken words.
                if overlap_tail and " " in overlap_tail:
                    overlap_tail = overlap_tail.split(" ", 1)[1]
                buffer = f"{overlap_tail}\n{para}".strip() if overlap_tail else para

        if buffer.strip():
            raw_chunks.append((section_title, buffer.strip()))

    chunks: list[DocumentChunk] = []
    idx = 0
    for section_title, body_text in raw_chunks:
        if len(body_text) < min_chunk_chars:
            continue
        chunk_id = f"{doc.doc_id}:{doc.content_sha256[:12]}:{idx}"
        embed_text = (
            f"Source: {doc.source_org} | Title: {doc.title} | "
            f"Section: {section_title} | Language: {doc.language}\n{body_text}"
        )
        chunks.append(
            DocumentChunk(
                point_id=deterministic_point_id(chunk_id),
                chunk_id=chunk_id,
                doc_id=doc.doc_id,
                chunk_index=idx,
                title=doc.title,
                section=section_title,
                url=doc.url,
                source_org=doc.source_org,
                language=doc.language,
                category=doc.category,
                content_sha256=doc.content_sha256,
                text=body_text,
                embed_text=embed_text,
            )
        )
        idx += 1

    # Ensure short but valid documents still produce at least one chunk.
    if not chunks and doc.text.strip():
        chunk_id = f"{doc.doc_id}:{doc.content_sha256[:12]}:0"
        body = doc.text.strip()[:chunk_size]
        chunks.append(
            DocumentChunk(
                point_id=deterministic_point_id(chunk_id),
                chunk_id=chunk_id,
                doc_id=doc.doc_id,
                chunk_index=0,
                title=doc.title,
                section=doc.title,
                url=doc.url,
                source_org=doc.source_org,
                language=doc.language,
                category=doc.category,
                content_sha256=doc.content_sha256,
                text=body,
                embed_text=f"Source: {doc.source_org} | Title: {doc.title}\n{body}",
            )
        )

    return chunks


def _split_by_headings(text: str, default_section: str) -> list[tuple[str, str]]:
    sections: list[tuple[str, str]] = []
    current_heading = default_section
    current_lines: list[str] = []

    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("## "):
            if current_lines:
                sections.append((current_heading, "\n".join(current_lines)))
                current_lines = []
            current_heading = stripped[3:].strip() or default_section
        else:
            current_lines.append(stripped)

    if current_lines:
        sections.append((current_heading, "\n".join(current_lines)))

    return sections


def _split_long_paragraph(text: str, chunk_size: int, chunk_overlap: int) -> list[str]:
    slices: list[str] = []
    start = 0
    step = max(1, chunk_size - chunk_overlap)
    while start < len(text):
        end = min(len(text), start + chunk_size)
        if end < len(text):
            space = text.rfind(" ", start + step // 2, end)
            if space > start:
                end = space
        piece = text[start:end].strip()
        if piece:
            slices.append(piece)
        if end >= len(text):
            break
        start = max(start + 1, end - chunk_overlap)
    return slices
