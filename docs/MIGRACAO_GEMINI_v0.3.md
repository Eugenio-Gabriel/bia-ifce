# Migração de OpenAI para Gemini (Bibliobot 2.0 v0.3)

## Objetivo

Não há mais chamadas à API OpenAI. Tanto a geração de respostas quanto a transformação de trechos/perguntas em embeddings usam a **API Gemini**, no nível gratuito quando elegível. Utilizamos requisições REST via `httpx` para não exigir um SDK pesado.

- **Geração de respostas:** `GEMINI_CHAT_MODEL=gemini-3.1-flash-lite` (alterável no `.env`; confirme disponibilidade no AI Studio).
- **Embeddings:** `GEMINI_EMBEDDING_MODEL=gemini-embedding-001`.
- **Vetores:** 1536 dimensões (normalizados), compatíveis com o esquema `VECTOR(1536)` existente.
- **Pesquisa:** modelos de embeddings usam `RETRIEVAL_DOCUMENT` na publicação e `RETRIEVAL_QUERY` no chat.
- **Frontend, backend, PostgreSQL e pgvector:** mantidos.
- **Chave:** apenas na API backend; nunca no código cliente ou no repositório.

## Como criar a chave gratuita

1. Abra https://aistudio.google.com/apikey (Google AI Studio).
2. Crie/selecione um projeto com acesso à **Free Tier** da Gemini API e gere uma chave. Os limites variam por região, modelo, conta e projeto; alguns projetos podem exigir verificação para acesso gratuito.
3. **Não habilite faturamento pago** se quiser operar estritamente no nível gratuito. Consulte o nível/cota real no AI Studio.
4. Copie `.env.example` para `.env` e cole a chave apenas em `GEMINI_API_KEY`.
5. Gere valores aleatórios fortes e diferentes para `DB_PASSWORD` e `ADMIN_TOKEN`.
6. Inicie com `docker compose up -d --build` e verifique `docker compose ps`.
7. Abra o site local, identifique o campus e faça perguntas. Somente documentos `published` serão consultados.

**Teste da geração (dentro do backend):**

```bash
docker compose exec backend python -c "from app.gemini_api import generate_text; print(generate_text('Responda apenas OK.', 'Responda em português.'))"
```

**Teste do embedding (dentro do backend):**

```bash
docker compose exec backend python -c "from app.gemini_api import embeddings_for; print(len(embeddings_for(['Biblioteca do IFCE'])[0]))"
```

O resultado esperado do segundo teste é `1536`. Cada teste consome parte da cota gratuita da API, ainda que não gere cobrança no projeto de nível gratuito.

## Migrando uma instalação anterior

Se você **ainda não publicou documentos**, simplesmente configure a nova chave e importe/publique as fontes com o painel administrativo. Não é necessária migração de banco.

Se já possui documentos **publicados com vetores da OpenAI**, **não use esses vetores para buscar** com embeddings Gemini. Os espaços vetoriais são incompatíveis mesmo quando ambos usam 1536 dimensões. Em janela de manutenção:

```bash
docker compose exec backend python -m app.reindex --dry-run
docker compose exec backend python -m app.reindex --apply
```

A reindexação usa os originais guardados no volume privado. Ela gera todos os vetores antes de substituir os anteriores, por documento, com transação no PostgreSQL. **Durante uma migração parcial, não disponibilize o chat público:** se ainda existir algum documento indexado pela OpenAI, a busca misturará espaços vetoriais. Interrompa a publicação pública até concluir a reindexação de todas as fontes. Repetir a reindexação demanda cota da API.

## Custo, limitações e privacidade

- O nível gratuito **não é ilimitado**. O Google aplica cotas por minuto, dia e tokens; quando a API retornar HTTP 429, o Bibliobot mostrará mensagem de cota esgotada e **não migrará automaticamente para uma API paga**.
- O fornecedor pode mudar preços, cotas ou disponibilidade. Considere um modelo local com Ollama como alternativa futura de independência, mas ele exige CPU/RAM apropriadas no servidor.
- **No Free Tier, o conteúdo enviado à Gemini API pode ser usado para melhoria dos produtos do Google**. Antes de publicar para usuários, avaliar a política de tratamento de dados e a permissão institucional para enviar trechos de documentos e perguntas de usuários ao provedor. Não enviar dados pessoais, documentos restritos ou material de terceiros sem autorização.
- A API gratuita **não elimina custos de servidor, domínio, armazenamento e manutenção** se hospedados externamente.
- A configuração não inclui ferramentas pagas de pesquisa online/grounding nem serviços transacionais de terceiros.

## Documentação oficial

- Preços e nível gratuito: https://ai.google.dev/gemini-api/docs/pricing
- Limites por conta/projeto: https://ai.google.dev/gemini-api/docs/rate-limits
- API REST de embeddings: https://ai.google.dev/api/embeddings
- Embeddings: https://ai.google.dev/gemini-api/docs/embeddings
- Geração de texto: https://ai.google.dev/gemini-api/docs/generate-content/text-generation
