"""Cliente REST da API Gemini para texto e embeddings; sem SDK pesado e sem OpenAI."""
import math
import re

import httpx
from .config import settings

API_ROOT = 'https://generativelanguage.googleapis.com/v1beta/models'
EMBEDDING_DIMENSIONS = 1536  # A estrutura pgvector da v0.2 já usa VECTOR(1536).


class GeminiUnavailable(RuntimeError):
    """Falha de acesso ao Gemini; a mensagem interna não deve chegar ao usuário."""


class GeminiQuotaExceeded(GeminiUnavailable):
    """O projeto ultrapassou a cota gratuita de utilização do Gemini."""


def _model_name(value: str) -> str:
    """Modelos são nomes simples, nunca URLs recebidas de usuários."""
    if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_.-]*', value):
        raise GeminiUnavailable('Nome de modelo Gemini inválido na configuração.')
    return value


def _post(model: str, method: str, payload: dict) -> dict:
    if not settings.gemini_api_key:
        raise GeminiUnavailable('GEMINI_API_KEY ausente; configure somente no servidor.')
    name = _model_name(model)
    if method not in ('embedContent', 'batchEmbedContents', 'generateContent'):
        raise GeminiUnavailable('Método Gemini não permitido.')
    try:
        with httpx.Client(timeout=httpx.Timeout(60.0, connect=12.0)) as http:
            response = http.post(
                f'{API_ROOT}/{name}:{method}',
                headers={'x-goog-api-key': settings.gemini_api_key,
                         'Content-Type': 'application/json'},
                json=payload,
            )
            if response.status_code == 429:
                raise GeminiQuotaExceeded('Cota do Gemini esgotada (HTTP 429).')
            response.raise_for_status()
            return response.json()
    except GeminiQuotaExceeded:
        raise
    except (httpx.HTTPError, ValueError) as exc:
        # Não repassar mensagens da API, corpos de resposta nem credenciais ao cliente.
        raise GeminiUnavailable(f'Falha ao acessar Gemini: {type(exc).__name__}') from None


def _normalize_vector(values: list[float]) -> list[float]:
    """O gemini-embedding-001 exige normalização manual em dimensões reduzidas."""
    if len(values) != EMBEDDING_DIMENSIONS:
        raise GeminiUnavailable('Dimensionalidade retornada pelo Gemini é incompatível.')
    if any(not math.isfinite(value) for value in values):
        raise GeminiUnavailable('Embedding Gemini com valor não finito.')
    magnitude = math.sqrt(sum(v * v for v in values))
    if magnitude <= 0:
        raise GeminiUnavailable('Embedding Gemini de magnitude zero.')
    return [v / magnitude for v in values]


def embeddings_for(texts: list[str], task_type: str = 'RETRIEVAL_DOCUMENT') -> list[list[float]]:
    """Gera embeddings para trechos ou perguntas, preservando a ordem de entrada."""
    if not texts:
        return []
    if task_type not in ('RETRIEVAL_DOCUMENT', 'RETRIEVAL_QUERY'):
        raise ValueError('Tipo de tarefa de embedding inválido.')
    model = _model_name(settings.embedding_model)
    result: list[list[float]] = []
    # Em lote, reduz o número de chamadas; o tier gratuito possui limites.
    for start in range(0, len(texts), 16):
        batch = texts[start:start + 16]
        requests = [
            {
                'model': f'models/{model}',
                'content': {'parts': [{'text': t}]},
                'taskType': task_type,
                'outputDimensionality': EMBEDDING_DIMENSIONS,
            }
            for t in batch
        ]
        data = _post(model, 'batchEmbedContents', {'requests': requests})
        embeddings = data.get('embeddings') or []
        if len(embeddings) != len(batch):
            raise GeminiUnavailable('O Gemini não retornou todos os embeddings solicitados.')
        for element in embeddings:
            result.append(_normalize_vector(element.get('values') or []))
    return result

FALLBACK_MODELS = ('gemini-3.5-flash-lite', 'gemini-3.1-flash-lite')


def generate_text(prompt: str, system_instruction: str) -> str:
    payload = {
        'systemInstruction': {'parts': [{'text': system_instruction}]},
        'contents': [{'role': 'user', 'parts': [{'text': prompt}]}],
        'generationConfig': {'maxOutputTokens': 1600, 'temperature': 0.7},
    }
    last_error: Exception | None = None
    for model in (settings.chat_model, *FALLBACK_MODELS):
        try:
            data = _post(model, 'generateContent', payload)
            break
        except GeminiUnavailable as exc:  # cota ou indisponibilidade: tenta o próximo
            last_error = exc
    else:
        raise last_error or GeminiUnavailable('Nenhum modelo Gemini respondeu.')
    candidates = data.get('candidates') or []
    if not candidates:
        raise GeminiUnavailable('O Gemini não retornou candidatos de resposta.')
    parts = (candidates[0].get('content') or {}).get('parts') or []
    return '\n'.join(part.get('text', '') for part in parts if isinstance(part.get('text'), str)).strip()


