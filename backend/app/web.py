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
CAMPUS_HOME = {
    'fortaleza': 'https://portal.ifce.edu.br/campus/fortaleza/',
    'juazeiro do norte': 'https://portal.ifce.edu.br/campus/juazeirodonorte/',
    'acopiara': 'https://portal.ifce.edu.br/campus/acopiara/',
}
CAMPUS_PAGES = {
    'fortaleza': [
        ('Biblioteca Waldyr Diogo de Siqueira — IFCE Fortaleza',
         'https://portal.ifce.edu.br/campus/fortaleza/biblioteca-waldyr-diogo-de-siqueira'),
        ('Biblioteca Waldyr Diogo de Siqueira — acervo IFCE',
         'https://acervo.ifce.edu.br/fortaleza/biblioteca-waldyr-diogo-de-siqueira'),
    ],
    'juazeiro do norte': [
        ('Biblioteca Carmem Helena Machado Guerreiro Sales — IFCE Juazeiro do Norte',
         'https://portal.ifce.edu.br/campus/juazeirodonorte/biblioteca-carmem-helena-machado-guerreiro-sales/'),
    ],
    'acopiara': [
        ('Biblioteca — IFCE Acopiara', 'https://portal.ifce.edu.br/campus/acopiara/'),
    ],
}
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


def _discover_official_pages(http: httpx.Client, campus: str, query: str, known: set) -> list[dict]:
    """Segue links do portal do campus que combinam com a pergunta (calendário, horário...)."""
    home = CAMPUS_HOME.get(campus)
    if not home:
        return []
    try:
        response = http.get(home, timeout=12.0, follow_redirects=True)
        if response.status_code != 200:
            return []
    except httpx.HTTPError:
        return []
    import unicodedata
    def norm(text: str) -> str:
        return ''.join(c for c in unicodedata.normalize('NFKD', text) if not unicodedata.combining(c)).lower()
    words = {w for w in re.findall(r'[a-z]{4,}', norm(query))}
    scored = []
    for href, label in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', response.text, flags=re.S | re.I):
        url = href if href.startswith('http') else 'https://portal.ifce.edu.br' + href
        if url in known or 'ifce.edu.br' not in url or url.endswith(('.pdf', '.jpg', '.png')):
            continue
        text = norm(_strip_tags(label) + ' ' + url)
        score = sum(1 for w in words if w in text)
        if score:
            scored.append((score, _strip_tags(label) or url, url))
    found = []
    for _, title, url in sorted(scored, reverse=True)[:3]:
        text = _fetch_page_text(http, url)
        if text:
            found.append({'title': title, 'url': url, 'snippet': text[:400], 'page_text': text})
            known.add(url)
    return found


CAMPUS_SLUG = {'fortaleza': 'fortaleza', 'juazeiro do norte': 'juazeirodonorte', 'acopiara': 'acopiara'}


def _semester_pages(campus: str) -> list[tuple[str, str]]:
    """Calendário acadêmico e horários do campus, com o semestre atual calculado."""
    import datetime
    slug = CAMPUS_SLUG.get(campus)
    if not slug:
        return []
    today = datetime.date.today()
    semester = 1 if today.month <= 6 else 2
    base = f'https://portal.ifce.edu.br/campus/{slug}'
    return [
        (f'Calendário acadêmico {today.year}.{semester} — IFCE',
         f'{base}/estudante/calendario-academico/calendario-academico-{today.year}{semester}'),
        ('Calendário acadêmico — IFCE', f'{base}/estudante/calendario-academico'),
        ('Horários de funcionamento — IFCE', f'{base}/campus/horarios-de-funcionamento'),
    ]


def search_web(query: str, campus: str) -> list[dict]:
    """Retorna até 4 fontes web relevantes, oficiais primeiro, com texto da página."""
    cache_key = f'{campus}|{query.lower().strip()}'
    cached = _cache.get(cache_key)
    if cached and time.time() - cached[0] < CACHE_TTL:
        return cached[1]
    search_query = f'{query} biblioteca IFCE {campus}'
    chosen: list[dict] = []
    try:
        with httpx.Client(headers=HEADERS, timeout=15.0) as http:
            # Páginas oficiais conhecidas do campus: fonte primária, sempre lidas.
            for title, url in CAMPUS_PAGES.get(campus, []) + _semester_pages(campus):
                text = _fetch_page_text(http, url)
                if text:
                    chosen.append({'title': title, 'url': url, 'snippet': text[:400], 'page_text': text})
            # Busca pública complementar (pode ser bloqueada em alguns servidores).
            try:
                response = http.get(
                    'https://search.brave.com/search',
                    params={'q': search_query, 'source': 'web', 'country': 'br', 'search_lang': 'pt'},
                )
                results = _parse_results(response.text) if response.status_code == 200 else []
            except httpx.HTTPError:
                results = []
            known = {c['url'] for c in chosen}
            chosen.extend(_discover_official_pages(http, campus, query, known))
            official = [r for r in results
                        if any(r['url'].split('/')[2].endswith(s) for s in OFFICIAL_SUFFIXES)
                        and r['url'] not in known]
            for item in (official or [r for r in results if r['url'] not in known])[:2]:
                if any(item['url'].split('/')[2].endswith(s) for s in OFFICIAL_SUFFIXES):
                    item['page_text'] = _fetch_page_text(http, item['url'])
                chosen.append(item)
    except httpx.HTTPError:
        pass
    chosen = chosen[:6]
    _cache[cache_key] = (time.time(), chosen)
    return chosen
