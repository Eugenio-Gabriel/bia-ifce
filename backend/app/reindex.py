"""Recria embeddings de fontes publicadas com o modelo Gemini configurado.

Uso no contêiner: python -m app.reindex --dry-run
                  python -m app.reindex --apply
Operação por documento é transacional: em caso de falha, preserva vetores antigos
naquele documento e pode ser repetida. Execute em janela de manutenção.
"""
import argparse
from pathlib import Path
from sqlalchemy import select, delete

from .db import SessionLocal
from .knowledge import extract_pages, make_chunks
from .models import Document, DocumentChunk, AuditEvent
from .gemini_api import embeddings_for, EMBEDDING_DIMENSIONS
from .config import settings


def main() -> int:
    parser = argparse.ArgumentParser(description='Reindexar fontes já publicadas no modelo Gemini.')
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--dry-run', action='store_true', help='Somente lista fontes, sem modificar o banco.')
    action.add_argument('--apply', action='store_true', help='Recria vetores no banco (usa cota da API Gemini).')
    parser.add_argument('--limit', type=int, default=None, help='Máximo de documentos por execução.')
    args = parser.parse_args()
    if args.limit is not None and args.limit <= 0:
        parser.error('--limit deve ser positivo.')
    with SessionLocal() as session:
        documents = session.scalars(select(Document).where(Document.status == 'published').order_by(Document.id)).all()
        if args.limit:
            documents = documents[:args.limit]
        print(f'Fontes publicadas encontradas: {len(documents)}; modelo Gemini: {settings.embedding_model}')
        if args.dry_run:
            for doc in documents:
                print(f'  [{doc.id}] {doc.title} | {doc.campus} | {doc.chunk_count} trechos')
            return 0
        if not settings.gemini_api_key:
            print('GEMINI_API_KEY não configurada.')
            return 2
        failures = 0
        for doc in documents:
            try:
                chunks = make_chunks(extract_pages(doc.original_filename, Path(doc.stored_path).read_bytes()))
                if not chunks or len(chunks) > 700:
                    raise ValueError('Documento sem texto suficiente ou grande demais para a versão atual.')
                vectors = embeddings_for([text for _, text in chunks])
                if len(vectors) != len(chunks) or any(len(v) != EMBEDDING_DIMENSIONS for v in vectors):
                    raise ValueError('Vetores inválidos retornados pela API.')
                # Troca todos os trechos apenas depois de receber todos os vetores.
                session.execute(delete(DocumentChunk).where(DocumentChunk.document_id == doc.id))
                for (page, text), vector in zip(chunks, vectors):
                    session.add(DocumentChunk(document_id=doc.id, page=page, content=text, embedding=vector))
                doc.chunk_count = len(chunks)
                session.add(AuditEvent(document_id=doc.id, action='reindex', details=f'model={settings.embedding_model};chunks={len(chunks)}'))
                session.commit()
                print(f'  OK [{doc.id}] {doc.title} - {len(chunks)} trechos')
            except Exception as exc:
                session.rollback()
                failures += 1
                print(f'  FALHA [{doc.id}] {doc.title}: {type(exc).__name__}. Vetores anteriores preservados.')
        print(f'Reindexação concluída: {len(documents)-failures} OK / {failures} falhas.')
        return 1 if failures else 0


if __name__ == '__main__':
    raise SystemExit(main())
