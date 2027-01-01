"""Pesquisa web gratuita da Bia: busca pública + páginas oficiais do IFCE.

Sem chave de API e sem custo: consulta um buscador público, prioriza domínios
oficiais (ifce.edu.br, gov.br) e lê o texto das páginas encontradas. Qualquer
falha degrada em silêncio para lista vazia — a conversa nunca quebra por causa
da pesquisa.
"""
import html
import re
import time

import httpx

HEADERS = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
OFFICIAL_SUFFIXES = ('ifce.edu.br', 'gov.br')
_cache: dict[str, tuple[float, list[dict]]] = {}
CACHE_TTL = 3600


def _strip_tags(fragment: str) -> str:
    text = re.sub(r'<script.*?</script>|<style.*?</style>', ' ', fragment, flags=re.S | re.I)
    text = re.sub(r'<[^>]+>', ' ', text)
    return re.sub(r'\s+', ' ', html.unescape(text)).strip()


def _parse_results(page: str, limit: int = 6) -> list[dict]:
    results = []
    blocks = page.split('data-type="web"')[1:]
    for block in blocks:
        title_match = re.search(r'search-snippet-title[^>]*title="([^"]+)"', block)
        cite_match = re.search(r'<cite[^>]*>(.*?)</cite>', block, flags=re.S)
        snippet_match = re.search(r'generic-snippet.*?<span[^>]*>(.*?)</span>', block, flags=re.S)
        if not title_match or not cite_match:
            continue
        cite = _strip_tags(cite_match.group(1)).replace(' ', '')
        url = cite.replace('›', '/')
        if not url.startswith('http'):
            url = 'https://' + url.lstrip('/')
        snippet = _strip_tags(snippet_match.group(1)) if snippet_match else ''
        results.append({'title': html.unescape(title_match.group(1)), 'url': url, 'snippet': snippet})
        if len(results) >= limit:
            break
    return results


def _fetch_page_text(http: httpx.Client, url: str, limit: int = 5000) -> str:
    try:
        response = http.get(url, timeout=12.0, follow_redirects=True)
        if response.status_code != 200 or 'text/html' not in response.headers.get('content-type', ''):
            return ''
        return _strip_tags(response.text)[:limit]
    except httpx.HTTPError:
        return ''


def search_web(query: str, campus: str) -> list[dict]:
    """Retorna até 4 fontes web relevantes, oficiais primeiro, com texto da página."""
    cache_key = f'{campus}|{query.lower().strip()}'
    cached = _cache.get(cache_key)
    if cached and time.time() - cached[0] < CACHE_TTL:
        return cached[1]
    search_query = f'{query} biblioteca IFCE {campus}'
    try:
        with httpx.Client(headers=HEADERS, timeout=15.0) as http:
            response = http.get(
                'https://search.brave.com/search',
                params={'q': search_query, 'source': 'web', 'country': 'br', 'search_lang': 'pt'},
            )
            if response.status_code != 200:
                return []
            results = _parse_results(response.text)
            official = [r for r in results if any(r['url'].split('/')[2].endswith(s) for s in OFFICIAL_SUFFIXES)]
            chosen = (official or results)[:4]
            for item in chosen[:2]:
                if any(item['url'].split('/')[2].endswith(s) for s in OFFICIAL_SUFFIXES):
                    item['page_text'] = _fetch_page_text(http, item['url'])
    except httpx.HTTPError:
        return []
    _cache[cache_key] = (time.time(), chosen)
    return chosen
