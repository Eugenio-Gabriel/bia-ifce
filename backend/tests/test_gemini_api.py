"""Os testes não usam uma chave real nem fazem chamadas para o Google."""
from types import SimpleNamespace
import math

import httpx
import pytest

from app import gemini_api as gemini

REAL_HTTPX_CLIENT = httpx.Client


@pytest.fixture
def gemini_mock(monkeypatch):
    captured = []
    def handler(request: httpx.Request):
        assert request.headers['x-goog-api-key'] == 'chave-de-teste'
        body = __import__('json').loads(request.content)
        captured.append((str(request.url), body))
        if request.url.path.endswith('batchEmbedContents'):
            count = len(body['requests'])
            return httpx.Response(200, json={'embeddings':[{'values':[3.0,4.0]+[0.0]*1534} for _ in range(count)]})
        if request.url.path.endswith('generateContent'):
            return httpx.Response(200, json={'candidates':[{'content':{'parts':[{'text':'Resposta'}, {'text':'com fontes [1].'}]}}]})
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    original_client = REAL_HTTPX_CLIENT
    monkeypatch.setattr(gemini.httpx, 'Client', lambda *a, **kw: original_client(transport=transport, timeout=kw.get('timeout')))
    monkeypatch.setattr(gemini, 'settings', SimpleNamespace(gemini_api_key='chave-de-teste', chat_model='gemini-3.1-flash-lite', embedding_model='gemini-embedding-001'))
    return captured


def test_document_embedding_dimensions_and_normalization(gemini_mock):
    vectors = gemini.embeddings_for(['Primeiro trecho', 'Segundo trecho'])
    assert len(vectors) == 2
    assert len(vectors[0]) == 1536
    assert math.isclose(vectors[0][0], 0.6)
    assert math.isclose(vectors[0][1], 0.8)
    assert math.isclose(math.sqrt(sum(x*x for x in vectors[0])), 1.0)
    url, req = gemini_mock[0]
    assert url.endswith('/gemini-embedding-001:batchEmbedContents')
    assert req['requests'][0]['taskType'] == 'RETRIEVAL_DOCUMENT'
    assert req['requests'][0]['outputDimensionality'] == 1536


def test_query_uses_distinct_embedding_task(gemini_mock):
    gemini.embeddings_for(['Quais são as regras de empréstimo?'], 'RETRIEVAL_QUERY')
    assert gemini_mock[0][1]['requests'][0]['taskType'] == 'RETRIEVAL_QUERY'


def test_batch_limits(gemini_mock):
    assert len(gemini.embeddings_for(['Artigo'] * 19)) == 19
    assert len(gemini_mock) == 2
    assert [len(r['requests']) for _, r in gemini_mock] == [16, 3]


def test_answer_uses_system_instructions_and_text(gemini_mock):
    assert gemini.generate_text('Pergunta', 'Não inventar informações') == 'Resposta\ncom fontes [1].'
    url, request = gemini_mock[0]
    assert url.endswith('/gemini-3.1-flash-lite:generateContent')
    assert request['systemInstruction']['parts'][0]['text'] == 'Não inventar informações'
    assert request['contents'][0]['parts'][0]['text'] == 'Pergunta'


def test_empty_inputs_do_not_call_api(gemini_mock):
    assert gemini.embeddings_for([]) == []
    assert gemini_mock == []


def test_invalid_task_type_rejected(gemini_mock):
    with pytest.raises(ValueError):
        gemini.embeddings_for(['texto'], 'UNKNOWN')


def test_without_key_does_not_call_provider(monkeypatch, gemini_mock):
    monkeypatch.setattr(gemini, 'settings', SimpleNamespace(gemini_api_key='', chat_model='gemini-3.1-flash-lite', embedding_model='gemini-embedding-001'))
    with pytest.raises(gemini.GeminiUnavailable):
        gemini.generate_text('pergunta', 'política')


def test_quota_429_not_paid_fallback(monkeypatch, gemini_mock):
    original_client = REAL_HTTPX_CLIENT
    monkeypatch.setattr(gemini.httpx, 'Client', lambda *a, **kw: original_client(transport=httpx.MockTransport(lambda _: httpx.Response(429)), timeout=kw.get('timeout')))
    with pytest.raises(gemini.GeminiQuotaExceeded):
        gemini.generate_text('pergunta', 'política')


def test_reject_wrong_embedding_dimensions(monkeypatch, gemini_mock):
    with pytest.raises(gemini.GeminiUnavailable):
        gemini._normalize_vector([0.4, 0.9])
