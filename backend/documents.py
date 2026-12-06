"""
TRACE — CV upload validation, text extraction and in-memory storage.

Privacy design
--------------
* Uploaded files are parsed from bytes in memory (``io.BytesIO``). TRACE itself never
  writes a CV to disk. (The web framework may spool an upload larger than 1 MB to an OS
  temporary file while the request is being received; ``main.py`` closes every upload
  when the request ends, which deletes that temporary file.)
* Extracted text is kept only in a process-local dictionary, for at most
  ``DOCUMENT_TTL_SECONDS``. It can be deleted at any time with
  ``DELETE /api/documents/{id}`` and disappears when the server restarts.
* Nothing in this module logs CV text, filenames, names or contact details — only opaque
  document IDs, file types and sizes.

Validation does not trust the filename or the browser: the extension must be allowed
AND the file's actual bytes must match that format, and every parser runs inside
size/page/expansion limits.
"""

from __future__ import annotations

import bisect
import codecs
import io
import logging
import os
import re
import secrets
import threading
import time
import unicodedata
import zipfile
from dataclasses import dataclass, field
from typing import Iterator, Optional

from backend import config
from backend.models import DocumentDetail, DocumentSegment, SourceLocation

logger = logging.getLogger("trace.documents")


class DocumentRejected(Exception):
    """A file failed validation or extraction. Messages are safe to show to the user."""

    def __init__(self, code: str, message: str, recovery: str):
        super().__init__(code)
        self.code = code
        self.message = message
        self.recovery = recovery


EXTRACTION_METHODS = {
    "pdf": "pypdf — reads the PDF's text layer page by page (no OCR)",
    "txt": "Plain-text decoding (UTF-8 or UTF-16), line by line",
    "docx": "python-docx — reads body paragraphs and table cells in document order",
}

LOCATION_SUPPORT = {
    "pdf": (
        "Citations point to PDF page numbers. Positions within a page and section names cannot be "
        "extracted reliably from a PDF, so TRACE does not show them."
    ),
    "txt": (
        "Citations point to line numbers in the text file. Plain text has no pages, so TRACE "
        "does not show page numbers."
    ),
    "docx": (
        "Citations point to paragraph numbers (non-empty paragraphs and table cells, counted in "
        "order). Page numbers depend on Word's layout and cannot be read reliably from a DOCX file, "
        "so TRACE does not show them. A heading is shown only when the document uses Word heading "
        "styles. Headers, footers, text boxes, footnotes and comments are not read."
    ),
}

_KIND_FOR_TYPE = {"pdf": "page", "txt": "line", "docx": "paragraph"}
_KIND_WORDS = {"page": ("Page", "Pages"), "line": ("Line", "Lines"), "paragraph": ("Paragraph", "Paragraphs")}

_CONTENT_DESCRIPTIONS = {
    "pdf": "a PDF",
    "zip": "a ZIP-based file (such as DOCX)",
    "ole": "an older Microsoft Office file (such as .doc)",
    "text": "plain text or an unrecognised format",
}


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------


@dataclass
class Segment:
    kind: str  # "page" | "line" | "paragraph"
    index: int  # 1-based
    text: str
    heading: Optional[str] = None

    @property
    def label(self) -> str:
        return f"{_KIND_WORDS[self.kind][0]} {self.index}"


def _range_label(kind: str, start: int, end: int) -> str:
    singular, plural = _KIND_WORDS[kind]
    return f"{singular} {start}" if start == end else f"{plural} {start}–{end}"


@dataclass
class StoredDocument:
    document_id: str
    filename: str
    file_type: str
    size_bytes: int
    segments: list[Segment]
    warnings: list[str] = field(default_factory=list)
    is_demo: bool = False
    created_at: float = field(default_factory=time.monotonic)

    def __post_init__(self) -> None:
        starts: list[int] = []
        pos = 0
        for seg in self.segments:
            starts.append(pos)
            pos += len(seg.text) + 1  # segments are joined with "\n"
        self._starts = starts
        self._text = "\n".join(seg.text for seg in self.segments)

    @property
    def text(self) -> str:
        """Full extracted text: segments joined with newlines. Offsets refer to this string."""
        return self._text

    @property
    def segment_kind(self) -> str:
        return _KIND_FOR_TYPE[self.file_type]

    @property
    def extraction_method(self) -> str:
        return EXTRACTION_METHODS[self.file_type]

    def location_for(self, start: int, end: int) -> SourceLocation:
        """Derive a source location from character offsets into ``self.text``."""
        first = max(0, bisect.bisect_right(self._starts, start) - 1)
        last = max(first, bisect.bisect_right(self._starts, max(start, end - 1)) - 1)
        s, e = self.segments[first], self.segments[last]
        label = _range_label(s.kind, s.index, e.index)
        heading = s.heading if s.kind == "paragraph" else None
        if heading:
            label += f" · under “{heading}”"
        return SourceLocation(
            kind=s.kind, label=label, start=s.index, end=e.index, heading=heading,
            char_start=start, char_end=end,
        )

    def expires_in_seconds(self) -> int:
        return max(0, int(config.DOCUMENT_TTL_SECONDS - (time.monotonic() - self.created_at)))

    def to_detail(self) -> DocumentDetail:
        return DocumentDetail(
            document_id=self.document_id,
            filename=self.filename,
            file_type=self.file_type,  # type: ignore[arg-type]
            size_bytes=self.size_bytes,
            char_count=len(self.text),
            segment_kind=self.segment_kind,  # type: ignore[arg-type]
            segment_count=len(self.segments),
            extraction_method=self.extraction_method,
            location_support=LOCATION_SUPPORT[self.file_type],
            warnings=list(self.warnings),
            is_demo=self.is_demo,
            expires_in_seconds=self.expires_in_seconds(),
            segments=[
                DocumentSegment(kind=s.kind, index=s.index, label=s.label, text=s.text, heading=s.heading)  # type: ignore[arg-type]
                for s in self.segments
            ],
        )


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------


def sanitize_filename(name: Optional[str]) -> str:
    """Keep only the base name, drop control characters and cap the length (display only)."""
    base = (name or "").replace("\\", "/").split("/")[-1]
    base = "".join(ch for ch in base if ch.isprintable()).strip()
    if len(base) > 120:
        stem, ext = os.path.splitext(base)
        base = stem[: 120 - len(ext)] + ext
    return base or "unnamed file"


def _sniff(data: bytes) -> str:
    head = data[:1024]
    if head.lstrip(b"\x00\t\n\r\f ").startswith(b"%PDF-"):
        return "pdf"
    if head.startswith(b"PK\x03\x04"):
        return "zip"
    if head.startswith(b"\xd0\xcf\x11\xe0"):
        return "ole"
    return "text"


_CONTENT_MATCHES = {"pdf": "pdf", "docx": "zip", "txt": "text"}


def _clean_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = "".join(
        ch for ch in text if ch in "\n\t" or unicodedata.category(ch) != "Cc"
    )
    return "\n".join(line.rstrip() for line in text.split("\n")).strip("\n")


# ---------------------------------------------------------------------------
# Extractors
# ---------------------------------------------------------------------------


def _extract_txt(data: bytes) -> tuple[list[Segment], list[str]]:
    if data.startswith(codecs.BOM_UTF16_LE) or data.startswith(codecs.BOM_UTF16_BE):
        try:
            text = data.decode("utf-16")
        except UnicodeDecodeError:
            text = None
    else:
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = None
    if text is None:
        raise DocumentRejected(
            "unreadable_text",
            "The text file is not valid UTF-8 or UTF-16 text.",
            "Open it in a text editor, save it with UTF-8 encoding, and upload it again.",
        )
    control = sum(1 for ch in text if unicodedata.category(ch) == "Cc" and ch not in "\n\r\t\f")
    if "\x00" in text or control > max(5, len(text) // 100):
        raise DocumentRejected(
            "binary_content",
            "The file contains binary data, not readable text.",
            "Upload the CV as a real text file, or upload the original PDF or DOCX.",
        )
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()  # trailing newline is not an extra line
    return [Segment("line", i, line.rstrip()) for i, line in enumerate(lines, start=1)], []


def _extract_pdf(data: bytes) -> tuple[list[Segment], list[str]]:
    from pypdf import PdfReader

    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            try:
                unlocked = reader.decrypt("")  # opens PDFs that only restrict printing/copying
            except Exception:
                unlocked = 0
            if not unlocked:
                raise DocumentRejected(
                    "encrypted_pdf",
                    "The PDF is password-protected, so its text cannot be read.",
                    "Remove the password (for example, export or print it to a new PDF) and upload it again.",
                )
        page_count = len(reader.pages)
    except DocumentRejected:
        raise
    except Exception:
        raise DocumentRejected(
            "unreadable_pdf",
            "The PDF could not be read. It may be damaged or use an unusual format.",
            "Re-export the CV to PDF from the original document, or upload it as DOCX or TXT.",
        )
    if page_count == 0:
        raise DocumentRejected(
            "unreadable_pdf", "The PDF has no pages.", "Check the file and upload it again."
        )
    if page_count > config.MAX_PDF_PAGES:
        raise DocumentRejected(
            "too_many_pages",
            f"The PDF has {page_count} pages; TRACE accepts at most {config.MAX_PDF_PAGES}.",
            "Upload only the CV itself, not a combined document.",
        )

    segments: list[Segment] = []
    warnings: list[str] = []
    blank_pages: list[int] = []
    for number, page in enumerate(reader.pages, start=1):
        try:
            text = page.extract_text() or ""
        except Exception:
            text = ""
            warnings.append(f"Page {number}: the text could not be extracted.")
        text = _clean_text(text)
        if not text.strip():
            blank_pages.append(number)
        segments.append(Segment("page", number, text))
    if blank_pages and len(blank_pages) < page_count:
        pages = ", ".join(str(p) for p in blank_pages)
        warnings.append(
            f"No selectable text on page(s) {pages}. They may be images; TRACE does not read text "
            "inside images (no OCR), so anything there was not analysed."
        )
    return segments, warnings


def _iter_docx_paragraphs(document) -> Iterator:
    """Body paragraphs and table-cell paragraphs, in document order (merged cells once)."""
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    for block in document.iter_inner_content():
        if isinstance(block, Paragraph):
            yield block
        elif isinstance(block, Table):
            for row in block.rows:
                seen: set[int] = set()
                for cell in row.cells:
                    key = id(cell._tc)
                    if key in seen:
                        continue
                    seen.add(key)
                    yield from cell.paragraphs


def _is_heading(paragraph) -> bool:
    try:
        name = (paragraph.style.name or "") if paragraph.style is not None else ""
    except Exception:
        return False
    return name.startswith("Heading") or name == "Title"


def _extract_docx(data: bytes) -> tuple[list[Segment], list[str]]:
    unreadable = DocumentRejected(
        "unreadable_docx",
        "The DOCX file could not be read. It may be damaged.",
        "Open it in Word or LibreOffice, save it again as .docx (or export it to PDF), and upload it again.",
    )
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            infos = archive.infolist()
            names = {i.filename for i in infos}
    except zipfile.BadZipFile:
        raise unreadable
    if "word/document.xml" not in names:
        raise DocumentRejected(
            "not_docx",
            "The file is a ZIP archive but not a Word document.",
            "Upload the CV as a .docx created by Word, Google Docs or LibreOffice, or as PDF/TXT.",
        )
    if len(infos) > 2000 or sum(i.file_size for i in infos) > config.MAX_DOCX_UNCOMPRESSED_BYTES:
        raise DocumentRejected(
            "docx_too_large",
            "The DOCX expands to far more content than a CV normally contains.",
            "Save a simplified copy (for example, without large images) and upload it again.",
        )

    try:
        import docx  # python-docx; its XML parser does not resolve external entities

        document = docx.Document(io.BytesIO(data))
        segments: list[Segment] = []
        heading: Optional[str] = None
        index = 0
        for paragraph in _iter_docx_paragraphs(document):
            text = _clean_text(paragraph.text or "").strip()
            if not text:
                continue
            index += 1
            if _is_heading(paragraph):
                segments.append(Segment("paragraph", index, text, None))
                heading = text[:80]
            else:
                segments.append(Segment("paragraph", index, text, heading))
    except DocumentRejected:
        raise
    except Exception:
        raise unreadable
    return segments, []


_EXTRACTORS = {"pdf": _extract_pdf, "txt": _extract_txt, "docx": _extract_docx}

_NO_TEXT_RECOVERY = {
    "pdf": "This PDF may be a scanned image. TRACE does not perform OCR — export the CV as a text-based PDF, DOCX or TXT.",
    "txt": "Check that you selected the right file.",
    "docx": "Check that the CV text is in the document body (not only in text boxes or images).",
}


def extract_document(filename: Optional[str], data: bytes, *, is_demo: bool = False) -> StoredDocument:
    """Validate an uploaded file and extract its text. Raises DocumentRejected with a safe message."""
    safe_name = sanitize_filename(filename)
    ext = os.path.splitext(safe_name)[1].lower()

    if ext == ".doc":
        raise DocumentRejected(
            "unsupported_type",
            "Older Word .doc files are not supported.",
            "Open the file in Word or LibreOffice, save it as .docx or PDF, and upload it again.",
        )
    if ext not in config.ALLOWED_EXTENSIONS:
        shown = ext or "files without an extension"
        raise DocumentRejected(
            "unsupported_type",
            f"{shown} is not a supported file type. TRACE accepts PDF, DOCX and TXT.",
            "Save the CV as a text-based PDF, a DOCX or a plain-text file and upload it again.",
        )
    if not data:
        raise DocumentRejected(
            "empty_file", "The file is empty.", "Check that you selected the right file and that it was saved correctly."
        )
    if len(data) > config.MAX_FILE_BYTES:
        raise DocumentRejected(
            "file_too_large",
            f"The file is larger than the {config.MAX_FILE_MB} MB limit.",
            "Upload a smaller file — for example, export the CV without images.",
        )

    file_type = config.ALLOWED_EXTENSIONS[ext]
    detected = _sniff(data)
    if detected != _CONTENT_MATCHES[file_type]:
        raise DocumentRejected(
            "content_mismatch",
            f"The file is named {ext} but its contents look like {_CONTENT_DESCRIPTIONS[detected]}.",
            "Make sure the extension matches the real format (re-save or re-export the file), then upload it again.",
        )

    segments, warnings = _EXTRACTORS[file_type](data)

    text_chars = sum(len(s.text) for s in segments)
    meaningful = sum(len(re.sub(r"\s", "", s.text)) for s in segments)
    if meaningful < config.MIN_EXTRACTED_CHARS:
        raise DocumentRejected(
            "no_text", "TRACE could not find enough readable text in this file.", _NO_TEXT_RECOVERY[file_type]
        )
    if text_chars > config.MAX_EXTRACTED_CHARS:
        raise DocumentRejected(
            "too_much_text",
            f"The file contains more than {config.MAX_EXTRACTED_CHARS:,} characters of text, which is far longer than a CV.",
            "Upload only the CV itself (no portfolios or combined documents).",
        )

    doc = StoredDocument(
        document_id="doc_" + secrets.token_urlsafe(12),
        filename=safe_name,
        file_type=file_type,
        size_bytes=len(data),
        segments=segments,
        warnings=warnings,
        is_demo=is_demo,
    )
    logger.info(
        "document extracted id=%s type=%s bytes=%d segments=%d", doc.document_id, file_type, len(data), len(segments)
    )
    return doc


# ---------------------------------------------------------------------------
# In-memory store (no persistence)
# ---------------------------------------------------------------------------


class DocumentStore:
    """Thread-safe, process-local store with a time-to-live. Nothing is written to disk."""

    def __init__(self) -> None:
        self._docs: dict[str, StoredDocument] = {}
        self._lock = threading.Lock()

    def _purge_expired_locked(self) -> None:
        now = time.monotonic()
        expired = [k for k, d in self._docs.items() if now - d.created_at > config.DOCUMENT_TTL_SECONDS]
        for key in expired:
            del self._docs[key]
        if expired:
            logger.info("expired %d document(s) from memory", len(expired))

    def add(self, doc: StoredDocument) -> None:
        with self._lock:
            self._purge_expired_locked()
            if len(self._docs) >= config.MAX_DOCUMENTS_IN_MEMORY:
                raise DocumentRejected(
                    "too_many_documents",
                    f"TRACE holds at most {config.MAX_DOCUMENTS_IN_MEMORY} CVs at a time.",
                    "Remove CVs you no longer need, then upload again.",
                )
            self._docs[doc.document_id] = doc

    def get(self, document_id: str) -> Optional[StoredDocument]:
        with self._lock:
            self._purge_expired_locked()
            return self._docs.get(document_id)

    def delete(self, document_id: str) -> bool:
        with self._lock:
            return self._docs.pop(document_id, None) is not None

    def clear(self) -> None:
        with self._lock:
            self._docs.clear()

    def __len__(self) -> int:
        with self._lock:
            return len(self._docs)


store = DocumentStore()
