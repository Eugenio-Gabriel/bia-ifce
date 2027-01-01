import io
import re
import zipfile
from pathlib import Path

import fitz
from docx import Document as DocxDocument


def validate_file(filename: str, content: bytes) -> str:
    ext = Path(filename).suffix.lower()
    if ext not in ('.pdf', '.txt', '.md', '.docx'):
        raise ValueError('Formato não suportado (use PDF, TXT, MD ou DOCX).')
    if ext == '.pdf' and not content.startswith(b'%PDF-'):
        raise ValueError('Arquivo PDF inválido.')
    if ext == '.docx' and not zipfile.is_zipfile(io.BytesIO(content)):
        raise ValueError('Arquivo DOCX inválido.')
    if ext in ('.txt', '.md'):
        try:
            content.decode('utf-8')
        except UnicodeDecodeError as exc:
            raise ValueError('Arquivos TXT e MD devem usar UTF-8.') from exc
    return ext


def extract_pages(filename: str, raw: bytes) -> list[tuple[int | None, str]]:
    ext = validate_file(filename, raw)
    if ext == '.pdf':
        with fitz.open(stream=raw, filetype='pdf') as pdf:
            return [(i + 1, page.get_text('text', sort=True)) for i, page in enumerate(pdf)]
    if ext == '.docx':
        doc = DocxDocument(io.BytesIO(raw))
        paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                paragraphs.append(' | '.join(cell.text for cell in row.cells))
        return [(None, '\n'.join(paragraphs))]
    return [(None, raw.decode('utf-8'))]


def make_chunks(pages: list[tuple[int | None, str]], size: int = 1300, overlap: int = 180) -> list[tuple[int | None, str]]:
    if size <= overlap:
        raise ValueError('Tamanho deve superar a sobreposição.')
    chunks: list[tuple[int | None, str]] = []
    for page_num, raw_text in pages:
        text = re.sub(r'\s+', ' ', raw_text).strip()
        if not text:
            continue
        cursor = 0
        while cursor < len(text):
            end = min(cursor + size, len(text))
            if end < len(text):
                split_at = text.rfind('. ', cursor + size // 2, end)
                if split_at > cursor:
                    end = split_at + 1
            content = text[cursor:end].strip()
            if len(content) >= 40:
                chunks.append((page_num, content))
            if end >= len(text):
                break
            cursor = max(cursor + 1, end - overlap)
    return chunks
