import hashlib
import os
import secrets
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import select, text, func
from sqlalchemy.orm import Session

from .ai import answer_question
from .gemini_api import embeddings_for, GeminiQuotaExceeded, EMBEDDING_DIMENSIONS
from .config import settings
from .db import get_session, initialize_database
from .knowledge import extract_pages, make_chunks, validate_file
from .models import Document, DocumentChunk, AuditEvent
from .policy import (
    CAMPUS_OPTIONS, CAMPUS_QUESTION, CAPABILITIES, NO_SOURCE,
    normalize_campus, is_capabilities_question, IDENTITY, is_identity_question, no_source_for_campus, infer_campus_from_message, is_only_campus_information,
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    if len(settings.admin_token) < 24 or settings.admin_token.lower() in ('changeme', 'example', 'admin') or settings.admin_token.startswith('SUBSTITUA'):
        raise RuntimeError('ADMIN_TOKEN deve ser uma chave aleatória forte de pelo menos 24 caracteres.')
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    initialize_database()
    yield


app = FastAPI(title='Bia API', version='0.3.0', lifespan=lifespan,
              docs_url=None, redoc_url=None)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.getenv('ALLOWED_ORIGINS', 'https://eugenio-gabriel.github.io').split(',') if o.strip()],
    allow_methods=['GET', 'POST'],
    allow_headers=['Content-Type', 'Authorization'],
)


@app.exception_handler(RuntimeError)
async def handle_runtime_error(_: Request, exc: RuntimeError):
    # Não divulgar erros internos de dependências ao usuário público.
    return JSONResponse(status_code=503, content={'detail': 'Serviço de IA indisponível no momento. Verifique a configuração no servidor.'})


class Message(BaseModel):
    role: str = Field(pattern='^(user|assistant)$')
    content: str = Field(max_length=1500)


class ChatRequest(BaseModel):
    campus: str | None = Field(default=None, max_length=120)
    message: str = Field(min_length=1, max_length=2400)
    history: list[Message] = Field(default_factory=list, max_length=6)


@app.get('/api/health')
def health(session: Session = Depends(get_session)):
    session.execute(text('SELECT 1'))
    return {'status': 'ok', 'ai_configured': bool(settings.gemini_api_key)}


@app.get('/api/campuses')
def campuses():
    return {'campuses': CAMPUS_OPTIONS}


@app.post('/api/chat')
def chat(data: ChatRequest, session: Session = Depends(get_session)):
    if is_capabilities_question(data.message):
        return {'answer': CAPABILITIES, 'sources': []}
    if is_identity_question(data.message):
        return {'answer': IDENTITY, 'sources': []}
    campus = normalize_campus(data.campus) or infer_campus_from_message(data.message)
    if not campus:
        return {'answer': CAMPUS_QUESTION, 'sources': [], 'needs_campus': True}
    if is_only_campus_information(data.message, campus):
        return {'answer': f'Entendi! Vou considerar o campus {campus.title()} nesta conversa. Qual é sua dúvida?', 'sources': [], 'campus': campus}
    available = session.scalar(select(func.count(Document.id)).where(
        Document.status == 'published', Document.campus.in_(['geral', campus])))
    if not available:
        return {'answer': no_source_for_campus(campus), 'sources': [], 'campus': campus}
    try:
        result = answer_question(session, campus, data.message, [h.model_dump() for h in data.history])
        result['campus'] = campus
        return result
    except GeminiQuotaExceeded:
        raise HTTPException(429, 'Limite gratuito do serviço de IA atingido. Tente novamente mais tarde.') from None
    except Exception as exc:
        # Falhas técnicas são registradas sem conteúdo da pergunta do usuário.
        print(f'ERROR chat request: {type(exc).__name__}', flush=True)
        raise HTTPException(503, 'Não foi possível gerar a resposta agora. Tente novamente mais tarde.') from None


def require_admin(authorization: str | None = Header(default=None)):
    prefix = 'Bearer '
    candidate = authorization[len(prefix):] if authorization and authorization.startswith(prefix) else ''
    if not candidate or not secrets.compare_digest(candidate, settings.admin_token):
        raise HTTPException(status_code=401, detail='Acesso administrativo não autorizado.')
    return True


def public_doc(d: Document):
    return {'id': d.id, 'title': d.title, 'filename': d.original_filename, 'campus': d.campus,
            'topic': d.topic, 'source_type': d.source_type,
            'authority_status': d.authority_status, 'status': d.status, 'supersedes_document_id': d.supersedes_document_id,
            'description': d.description, 'public_url': d.public_url,
            'char_count': d.char_count, 'chunk_count': d.chunk_count,
            'created_at': d.created_at.isoformat() if d.created_at else None}


@app.get('/api/admin/documents', dependencies=[Depends(require_admin)])
def list_documents(session: Session = Depends(get_session)):
    documents = session.scalars(select(Document).order_by(Document.id.desc())).all()
    return {'documents': [public_doc(d) for d in documents]}


@app.post('/api/admin/documents', dependencies=[Depends(require_admin)])
async def upload_document(
    file: UploadFile = File(...),
    title: str = Form(...),
    campus: str = Form('geral'),
    topic: str = Form('servicos'),
    source_type: str = Form('documento'),
    authority_status: str = Form('nao_verificado'),
    description: str = Form(''),
    public_url: str = Form(''),
    supersedes_document_id: int = Form(0),
    session: Session = Depends(get_session),
):
    if not (1 <= len(title.strip()) <= 400):
        raise HTTPException(422, 'Título inválido.')
    if len(description) > 3000 or len(topic) > 120:
        raise HTTPException(422, 'Metadados muito extensos.')
    campus_normalized = normalize_campus(campus) or 'geral'
    if authority_status not in ('aprovado', 'minuta', 'material_didatico', 'nao_verificado'):
        raise HTTPException(422, 'Classificação de autoridade inválida.')
    name = (file.filename or '').split('/')[-1].split('\\')[-1]
    content = await file.read(settings.max_upload_bytes + 1)
    if not content or len(content) > settings.max_upload_bytes:
        raise HTTPException(413, 'Arquivo vazio ou maior que 20 MB.')
    try:
        suffix = validate_file(name, content)
        pages = extract_pages(name, content)
        chars = sum(len(t.strip()) for _, t in pages)
    except (ValueError, Exception) as exc:
        raise HTTPException(422, f'Falha de leitura do documento: {type(exc).__name__}.') from None
    # Documento sem texto permanece em revisão e necessita extração/OCR.
    filename = f'{uuid.uuid4().hex}{suffix}'
    path = str(Path(settings.upload_dir) / filename)
    Path(path).write_bytes(content)
    if supersedes_document_id:
        previous = session.get(Document, supersedes_document_id)
        if not previous or previous.campus != campus_normalized or previous.status != 'published':
            Path(path).unlink(missing_ok=True)
            raise HTTPException(409, 'Documento substituído deve estar publicado e pertencer ao mesmo campus.')
    existing = session.scalar(select(Document).where(
        Document.content_sha256 == hashlib.sha256(content).hexdigest(),
        Document.campus == campus_normalized, Document.status != 'archived'))
    if existing:
        Path(path).unlink(missing_ok=True)
        raise HTTPException(409, 'Este arquivo já foi cadastrado neste campus.')
    document = Document(title=title.strip(), original_filename=name, stored_path=path,
                        content_sha256=hashlib.sha256(content).hexdigest(),
                        campus=campus_normalized, topic=topic, source_type=source_type,
                        authority_status=authority_status, status='draft',
                        description=description, public_url=public_url or None, char_count=chars,
                        supersedes_document_id=supersedes_document_id or None)
    session.add(document)
    session.flush()
    session.add(AuditEvent(document_id=document.id, action='upload', details=f'sha256={document.content_sha256}'))
    session.commit()
    return {'document': public_doc(document), 'warning': 'PDF sem texto selecionável — requer OCR antes da publicação.' if chars < 100 else None}


@app.post('/api/admin/documents/{document_id}/publish', dependencies=[Depends(require_admin)])
def publish_document(document_id: int, session: Session = Depends(get_session)):
    document = session.get(Document, document_id)
    if not document:
        raise HTTPException(404, 'Documento não encontrado.')
    if document.status == 'published':
        return {'document': public_doc(document)}
    if document.status == 'archived':
        raise HTTPException(409, 'Documento arquivado. Envie nova versão.')
    if document.authority_status in ('minuta', 'nao_verificado'):
        raise HTTPException(409, 'Fonte provisória/não verificada. Confirme validade antes de publicar e classifique adequadamente.')
    content = Path(document.stored_path).read_bytes()
    chunks = make_chunks(extract_pages(document.original_filename, content))
    if not chunks:
        raise HTTPException(422, 'Documento não contém texto indexável. Revise o arquivo ou faça OCR autorizado.')
    if len(chunks) > 700:
        raise HTTPException(422, 'Documento muito extenso para indexação nesta versão.')
    try:
        vectors = embeddings_for([text for _, text in chunks])
        if len(vectors) != len(chunks):
            raise ValueError('Quantidade de vetores incorreta')
        if any(len(vector) != EMBEDDING_DIMENSIONS for vector in vectors):
            raise ValueError('Dimensão incorreta para a base vetorial atual.')
        for (page, text_chunk), embedding in zip(chunks, vectors):
            session.add(DocumentChunk(document_id=document.id, page=page, content=text_chunk, embedding=embedding))
        document.status = 'published'
        document.chunk_count = len(chunks)
        if document.supersedes_document_id:
            previous = session.get(Document, document.supersedes_document_id)
            if not previous or previous.status != 'published' or previous.campus != document.campus:
                raise ValueError('Versão anterior inválida ou já arquivada')
            previous.status = 'archived'
            session.add(AuditEvent(document_id=previous.id, action='superseded', details=f'new_document_id={document.id}'))
        session.add(AuditEvent(document_id=document.id, action='publish', details=f'chunks={len(chunks)}'))
        session.commit()
    except GeminiQuotaExceeded:
        session.rollback()
        raise HTTPException(429, 'Cota gratuita do Gemini esgotada durante a indexação. Tente depois.') from None
    except Exception as exc:
        session.rollback()
        print(f'ERROR indexing document {document_id}: {type(exc).__name__}', flush=True)
        raise HTTPException(503, 'Não foi possível indexar o documento. Verifique o serviço Gemini.') from None
    return {'document': public_doc(document)}


@app.post('/api/admin/documents/{document_id}/archive', dependencies=[Depends(require_admin)])
def archive_document(document_id: int, session: Session = Depends(get_session)):
    document = session.get(Document, document_id)
    if not document:
        raise HTTPException(404, 'Documento não encontrado.')
    document.status = 'archived'
    session.add(AuditEvent(document_id=document.id, action='archive'))
    session.commit()
    return {'document': public_doc(document)}
