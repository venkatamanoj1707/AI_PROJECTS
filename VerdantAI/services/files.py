"""Text extraction in memory, with explicit bounds and no persistent uploads."""
import io
import zipfile
from pathlib import Path

from pypdf import PdfReader
from docx import Document
from werkzeug.utils import secure_filename

MAX_TEXT = 20000
ALLOWED = {".txt", ".md", ".pdf", ".docx", ".eml"}


def extract_upload(upload):
    name = secure_filename(upload.filename or "document")
    suffix = Path(name).suffix.lower()
    if suffix not in ALLOWED:
        raise ValueError("Choose a TXT, MD, PDF, DOCX, or EML file.")
    raw = upload.read(5 * 1024 * 1024 + 1)
    if len(raw) > 5 * 1024 * 1024:
        raise ValueError("The file must be 5 MB or smaller.")
    if not raw:
        raise ValueError("This file is empty.")
    if suffix == ".pdf":
        if not raw.startswith(b"%PDF-"):
            raise ValueError("This does not look like a valid PDF.")
        try:
            reader = PdfReader(io.BytesIO(raw))
            if reader.is_encrypted:
                raise ValueError("Password-protected PDFs are not supported. Upload an unlocked copy.")
            if len(reader.pages) > 30:
                raise ValueError("Choose a PDF with 30 pages or fewer.")
            content = []
            total = 0
            for page in reader.pages:
                extracted = page.extract_text() or ""
                content.append(extracted)
                total += len(extracted)
                if total > MAX_TEXT:
                    break
            text = "\n".join(content)
        except ValueError:
            raise
        except Exception:
            raise ValueError("The PDF could not be read. Try a text PDF or paste its contents.") from None
    elif suffix == ".docx":
        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as archive:
                if sum(item.file_size for item in archive.infolist()) > 25 * 1024 * 1024 or len(archive.infolist()) > 1000:
                    raise ValueError("The expanded document is too large. Paste the relevant text instead.")
            document = Document(io.BytesIO(raw))
            paragraphs = [paragraph.text for paragraph in document.paragraphs]
            paragraphs.extend(" | ".join(cell.text for cell in row.cells) for table in document.tables for row in table.rows)
            text = "\n".join(paragraphs)
        except ValueError:
            raise
        except Exception:
            raise ValueError("The DOCX could not be read. Try another document or paste its contents.") from None
    else:
        try:
            if b"\x00" in raw[:4096]:
                raise ValueError("This looks like a binary file. Use a UTF-8 text document.")
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise ValueError("The text file must use UTF-8 encoding. Save it as UTF-8 and try again.") from None
    if not text.strip():
        raise ValueError("No readable text was found. Scanned PDFs need OCR before uploading.")
    return {"filename": name, "text": text[:MAX_TEXT], "characters": min(len(text), MAX_TEXT),
            "truncated": len(text) > MAX_TEXT,
            "notice": "Only the first 20,000 characters will be used." if len(text) > MAX_TEXT else "Text extracted. Review it before sending."}
