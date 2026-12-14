from pathlib import Path
from pypdf import PdfReader
from docx import Document
from docx.text.paragraph import Paragraph
from docx.table import Table
from openpyxl import load_workbook
from pptx import Presentation


def load_pdf(path: Path) -> list[dict]:
    reader = PdfReader(str(path))
    pages = []
    for i, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            pages.append({"text": text, "source": path.name, "page": i})
    return pages


def load_text(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8", errors="ignore").strip()
    return [{"text": text, "source": path.name, "page": 1}] if text else []


def load_docx(path: Path) -> list[dict]:
    """Split DOCX into sections at Heading styles. Each section = one 'page'."""
    doc = Document(str(path))
    sections: list[dict] = []
    current_lines: list[str] = []
    page_num = 1

    for block in doc.element.body:
        if block.tag.endswith("}p"):
            para = Paragraph(block, doc)
            text = para.text.strip()
            if not text:
                continue
            style_name = para.style.name if para.style else ""
            is_heading = style_name.startswith("Heading")
            if is_heading and current_lines:
                sections.append({
                    "text": "\n\n".join(current_lines),
                    "source": path.name,
                    "page": page_num,
                })
                page_num += 1
                current_lines = [text]
            else:
                current_lines.append(text)
        elif block.tag.endswith("}tbl"):
            table = Table(block, doc)
            rows = []
            for row in table.rows:
                cells = [c.text.strip() for c in row.cells]
                if any(cells):
                    rows.append(" | ".join(cells))
            if rows:
                current_lines.append("\n".join(rows))

    if current_lines:
        sections.append({
            "text": "\n\n".join(current_lines),
            "source": path.name,
            "page": page_num,
        })

    return sections


def load_xlsx(path: Path) -> list[dict]:
    wb = load_workbook(str(path), read_only=True, data_only=True)
    docs: list[dict] = []
    aliases = {
        "entreprise": "Entreprise (Company)",
        "poste": "Poste (Role)",
        "statut": "Statut (Status)",
        "date": "Date",
        "type de candidature": "Type de candidature (Application type)",
        "date de relance": "Date de relance (Follow-up)",
        "date de réponse": "Date de réponse (Response date)",
        "lien annonce": "Lien annonce (Job link)",
        "commentaires": "Commentaires (Comments)",
    }
    for sheet_idx, sheet_name in enumerate(wb.sheetnames, start=1):
        sheet = wb[sheet_name]
        rows = list(sheet.iter_rows(values_only=True))
        if len(rows) < 2:
            continue
        headers = []
        for i, h in enumerate(rows[0]):
            h_str = str(h).strip() if h is not None and str(h).strip() else f"col_{i}"
            headers.append(aliases.get(h_str.lower(), h_str))
        lines = [f"File: {path.name} | Sheet: {sheet_name}"]
        for row_idx, row in enumerate(rows[1:], start=2):
            if all(v is None or str(v).strip() == "" for v in row):
                continue
            cells = []
            for h, v in zip(headers, row):
                if v is None or str(v).strip() == "":
                    continue
                cells.append(f"{h}: {v}")
            if cells:
                lines.append(f"Row {row_idx}: " + " | ".join(cells))
        if len(lines) > 1:
            docs.append({
                "text": "\n".join(lines),
                "source": path.name,
                "page": sheet_idx,
            })
    wb.close()
    return docs


def load_pptx(path: Path) -> list[dict]:
    """Each slide = one 'page'. All text boxes + tables concatenated."""
    prs = Presentation(str(path))
    slides: list[dict] = []
    for i, slide in enumerate(prs.slides, start=1):
        parts: list[str] = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    text = "".join(run.text for run in para.runs).strip()
                    if text:
                        parts.append(text)
            if shape.has_table:
                for row in shape.table.rows:
                    cells = [c.text.strip() for c in row.cells]
                    if any(cells):
                        parts.append(" | ".join(cells))
        if parts:
            slides.append({"text": "\n".join(parts), "source": path.name, "page": i})
    return slides


def load_documents(folder: Path) -> list[dict]:
    docs: list[dict] = []
    for path in sorted(folder.iterdir()):
        if not path.is_file():
            continue
        suffix = path.suffix.lower()
        try:
            if suffix == ".pdf":
                docs.extend(load_pdf(path))
            elif suffix in {".txt", ".md"}:
                docs.extend(load_text(path))
            elif suffix == ".docx":
                docs.extend(load_docx(path))
            elif suffix == ".xlsx":
                docs.extend(load_xlsx(path))
            elif suffix == ".pptx":
                docs.extend(load_pptx(path))
        except Exception as e:
            print(f"  ⚠️  failed to load {path.name}: {e}")
    return docs