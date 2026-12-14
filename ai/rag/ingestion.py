from __future__ import annotations

import hashlib
import io
import os
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from docx import Document as DocxDocument
from pypdf import PdfReader

ALLOWED_EXTENSIONS: dict[str, set[str]] = {
    ".md": {"text/markdown", "text/plain", "text/x-markdown", "application/octet-stream"},
    ".txt": {"text/plain", "application/octet-stream"},
    ".pdf": {"application/pdf"},
    ".docx": {
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/octet-stream",
    },
}

DEFAULT_MAX_FILE_BYTES = 10 * 1024 * 1024


class DocumentValidationError(ValueError):
    """Raised when an uploaded knowledge document fails validation."""

    def __init__(self, message: str, error_code: str = "FILE_INVALID") -> None:
        super().__init__(message)
        self.error_code = error_code


class DocumentExtractionError(ValueError):
    """Raised when text cannot be extracted from a document."""


@dataclass(frozen=True)
class ExtractedPage:
    text: str
    page_number: int | None = None


@dataclass(frozen=True)
class DocumentChunk:
    chunk_index: int
    heading: str | None
    content: str
    content_hash: str
    page_number: int | None
    source_filename: str
    document_version: int
    word_count: int


def compute_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sanitize_filename(filename: str) -> str:
    """Strip directory components and unsafe characters to prevent path traversal."""
    base = os.path.basename(filename or "").strip()
    base = unicodedata.normalize("NFC", base)
    base = re.sub(r"[^\w.\- ]+", "_", base, flags=re.UNICODE)
    base = base.strip(". ")
    if not base or ".." in base:
        raise DocumentValidationError("Invalid filename.")
    return base[:255]


def validate_document_file(
    filename: str,
    content_bytes: bytes,
    mime_type: str | None = None,
    max_bytes: int = DEFAULT_MAX_FILE_BYTES,
) -> tuple[str, str, str]:
    """Validate extension, size, non-empty content, and MIME type."""
    safe_name = sanitize_filename(filename)
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise DocumentValidationError(
            f"Unsupported file type '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}.",
            "UNSUPPORTED_DOCUMENT",
        )
    if not content_bytes or len(content_bytes.strip()) == 0:
        raise DocumentValidationError("Document file is empty.")
    if len(content_bytes) > max_bytes:
        raise DocumentValidationError(
            f"Document exceeds maximum allowed size of {max_bytes // (1024 * 1024)} MB.", "FILE_TOO_LARGE"
        )

    normalized_mime = (mime_type or "").split(";")[0].strip().lower()
    if not normalized_mime:
        normalized_mime = {
            ".md": "text/markdown",
            ".txt": "text/plain",
            ".pdf": "application/pdf",
            ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        }[ext]
    elif normalized_mime not in ALLOWED_EXTENSIONS[ext]:
        raise DocumentValidationError(
            f"MIME type '{normalized_mime}' does not match extension '{ext}'.", "UNSUPPORTED_DOCUMENT"
        )

    return safe_name, ext.lstrip("."), normalized_mime


def clean_text(raw_text: str) -> str:
    """Normalize Unicode NFC and whitespace while preserving Vietnamese diacritics, headings, and numbers."""
    text = unicodedata.normalize("NFC", raw_text or "")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    cleaned_lines: list[str] = []
    blank_run = 0
    for line in lines:
        if not line:
            blank_run += 1
            if blank_run <= 1:
                cleaned_lines.append("")
        else:
            blank_run = 0
            cleaned_lines.append(line)
    return "\n".join(cleaned_lines).strip()


def extract_pages(file_type: str, content_bytes: bytes) -> list[ExtractedPage]:
    """Extract cleaned text pages/sections from md, txt, pdf, or docx bytes."""
    ft = file_type.lower().lstrip(".")
    if ft in {"md", "txt"}:
        try:
            text = content_bytes.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise DocumentExtractionError("Text/Markdown file must be UTF-8 encoded.") from exc
        cleaned = clean_text(text)
        if not cleaned:
            raise DocumentExtractionError("Document contains no readable text.")
        return [ExtractedPage(text=cleaned, page_number=None)]

    if ft == "pdf":
        try:
            reader = PdfReader(io.BytesIO(content_bytes))
        except Exception as exc:
            raise DocumentExtractionError(f"Failed to read PDF: {exc}") from exc
        pages: list[ExtractedPage] = []
        for idx, page in enumerate(reader.pages, start=1):
            cleaned = clean_text(page.extract_text() or "")
            if cleaned:
                pages.append(ExtractedPage(text=cleaned, page_number=idx))
        if not pages:
            raise DocumentExtractionError(
                "PDF contains no extractable text (scanned/image-only PDFs are not supported in MVP)."
            )
        return pages

    if ft == "docx":
        try:
            doc = DocxDocument(io.BytesIO(content_bytes))
        except Exception as exc:
            raise DocumentExtractionError(f"Failed to read DOCX: {exc}") from exc
        paragraphs = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
        cleaned = clean_text("\n\n".join(paragraphs))
        if not cleaned:
            raise DocumentExtractionError("DOCX contains no readable text.")
        return [ExtractedPage(text=cleaned, page_number=None)]

    raise DocumentExtractionError(f"Unsupported file type for extraction: {file_type}")


_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+)$")


def _split_paragraphs_with_headings(text: str) -> list[tuple[str | None, str]]:
    """Pair each paragraph with the most recent Markdown heading."""
    blocks = [b.strip() for b in text.split("\n\n") if b.strip()]
    result: list[tuple[str | None, str]] = []
    current_heading: str | None = None
    for block in blocks:
        lines = block.splitlines()
        first = lines[0].strip()
        m = _HEADING_RE.match(first)
        if m:
            current_heading = m.group(2).strip()[:300]
            if len(lines) == 1:
                continue
        result.append((current_heading, block))
    return result


def chunk_pages(
    pages: list[ExtractedPage],
    source_filename: str,
    document_version: int = 1,
    target_words: int = 280,
    overlap_words: int = 50,
) -> list[DocumentChunk]:
    """Create paragraph-aware overlapping chunks preserving headings and policy clauses."""
    chunks: list[DocumentChunk] = []
    chunk_idx = 0

    for page in pages:
        para_pairs = _split_paragraphs_with_headings(page.text)
        if not para_pairs:
            continue

        buf_paras: list[str] = []
        buf_words = 0
        buf_heading: str | None = para_pairs[0][0]

        def flush_buffer(heading_val: str | None) -> None:
            nonlocal chunk_idx
            joined = "\n\n".join(buf_paras).strip()
            if not joined:
                return
            content_hash = hashlib.sha256(joined.encode("utf-8")).hexdigest()
            chunks.append(
                DocumentChunk(
                    chunk_index=chunk_idx,
                    heading=heading_val,
                    content=joined,
                    content_hash=content_hash,
                    page_number=page.page_number,
                    source_filename=source_filename,
                    document_version=document_version,
                    word_count=len(joined.split()),
                )
            )
            chunk_idx += 1

        for heading, para in para_pairs:
            p_words = len(para.split())
            # Flush before a new heading section if current buffer is already substantial
            if buf_paras and (
                buf_words + p_words > target_words
                or (heading and heading != buf_heading and buf_words >= target_words // 2)
            ):
                flush_buffer(buf_heading)
                # Build overlap tail from last paragraph(s) up to overlap_words
                overlap_paras: list[str] = []
                ow = 0
                for prev in reversed(buf_paras):
                    pw = len(prev.split())
                    if ow + pw <= overlap_words or not overlap_paras:
                        overlap_paras.insert(0, prev)
                        ow += pw
                    if ow >= overlap_words:
                        break
                # Avoid carrying old section into a new heading when heading changes
                if heading and heading != buf_heading:
                    buf_paras = []
                    buf_words = 0
                else:
                    buf_paras = overlap_paras
                    buf_words = ow
                buf_heading = heading or buf_heading

            if not buf_paras:
                buf_heading = heading
            buf_paras.append(para)
            buf_words += p_words

        if buf_paras:
            flush_buffer(buf_heading)

    if not chunks:
        raise DocumentExtractionError("Document produced zero non-empty chunks.")
    return chunks


def extract_and_chunk(
    filename: str,
    content_bytes: bytes,
    mime_type: str | None = None,
    document_version: int = 1,
    max_bytes: int = DEFAULT_MAX_FILE_BYTES,
    target_words: int = 280,
    overlap_words: int = 50,
) -> dict[str, Any]:
    """Validate, hash, extract, clean, and chunk a document in one pass."""
    safe_name, file_type, normalized_mime = validate_document_file(
        filename=filename,
        content_bytes=content_bytes,
        mime_type=mime_type,
        max_bytes=max_bytes,
    )
    checksum = compute_sha256(content_bytes)
    pages = extract_pages(file_type=file_type, content_bytes=content_bytes)
    chunks = chunk_pages(
        pages=pages,
        source_filename=safe_name,
        document_version=document_version,
        target_words=target_words,
        overlap_words=overlap_words,
    )
    return {
        "safe_filename": safe_name,
        "file_type": file_type,
        "mime_type": normalized_mime,
        "file_size": len(content_bytes),
        "checksum": checksum,
        "chunks": chunks,
    }
