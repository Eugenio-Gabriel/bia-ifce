# Bibliobot 2.0 — Primeira implementação técnica (v0.3.0 — API Gemini gratuita)

Aplicação web independente para mediação informacional das bibliotecas do IFCE, baseada no escopo do projeto de pesquisa *Inteligência Artificial em Bibliotecas do IFCE: Mediação, Acesso e Democratização do Conhecimento*.

## Incluído nesta entrega

- Interface React para conversar, selecionar o campus e consultar fontes vinculadas às respostas.
- Backend FastAPI com rota de chat e integração à API REST do Google Gemini (Free Tier, quando elegível).
- Ingestão de PDF, DOCX, TXT e Markdown pelo painel administrativo, com validação de arquivo.
- PostgreSQL/pgvector, busca semântica por campus e geração de embeddings.
- Fontes em estado `draft`, `published` ou `archived`; somente fontes publicadas entram na recuperação. É possível substituir uma fonte publicada por outra no mesmo campus, arquivando a versão anterior na publicação da nova.
- Bloqueio de documentos marcados como `minuta` ou `nao_verificado` na publicação, até reclassificação por curadoria.
- Exigência de campus antes da pergunta (exceto perguntas sobre o que o agente faz).
- Bloqueio explícito do contato inoperante de Juazeiro do Norte, inclusive em trechos recuperados.
- Docker Compose com PostgreSQL, API, frontend e Caddy (publicação via HTTPS no domínio configurado).
- Instruções originais do GPT preservadas em `prompts/INSTRUCOES_GPT_ORIGINAL.txt`.
- Manifesto de 10 documentos da base inicial em `seeds/manifest.json` (não inclui os PDFs originais por padrão).

## Execução rápida com Docker

1. Instale Docker Engine com Compose plugin e libere portas 80/443 na máquina que hospedará a aplicação.
2. Copie `.env.example` para `.env`. Crie segredos locais, preferencialmente com `python -c "import secrets;print(secrets.token_urlsafe(48))"`. Configure `DB_PASSWORD` e `ADMIN_TOKEN` com valores diferentes e seguros.
3. Crie uma chave Gemini em https://aistudio.google.com/apikey e preencha `GEMINI_API_KEY` no `.env` **somente no servidor** (nunca no frontend nem no Git). Mantenha o projeto na modalidade gratuita se quiser evitar cobrança.
4. Execute `docker compose up -d --build`.
5. Abra `http://localhost` em ambiente local; acesse a área `Administração` e informe o valor de `ADMIN_TOKEN`.
6. Carregue os documentos oficiais no painel e **publique** os já validados. A publicação gera embeddings e começa a alimentar a busca. Verifique a extração antes da publicação.
7. Faça uma pergunta com um campus selecionado. Sem chave de API ou fontes publicadas, o sistema exibirá a indisponibilidade ou ausência de conhecimento, em vez de inventar respostas.

**Atenção:** o pacote **não** leva credenciais, não inclui os PDFs recebidos e não está publicado em servidor algum. Você deve mantê-los em sua máquina e importá-los com o painel ou o script. Não há necessidade de reenviar ao ChatGPT para continuar o desenvolvimento.

### Importação em lote dos dez documentos recebidos

Coloque os arquivos originais com os mesmos nomes do manifesto numa pasta local. Depois da aplicação subir:

```bash
pip install httpx
export ADMIN_TOKEN='mesmo-valor-definido-no-env'
python scripts/import_initial.py --source-dir '/caminho/para/os-pdfs' --url http://localhost
```

O script cadastra **rascunhos**, não publica de forma automática. Isso evita colocar no ar a minuta de Juazeiro, normas ainda não homologadas e PDFs sem texto selecionável.

## Arquitetura

```text
Navegador ──HTTPS──> Caddy ───> React/Nginx
                        └─────> FastAPI ──> PostgreSQL + pgvector
                                          └─> Gemini (chat + embeddings) · Free Tier
```

O frontend só chama `/api` pela mesma origem. A chave Gemini existe apenas no backend. PDFs são armazenados em volume privado. Não existe endpoint público para baixar os documentos privados.

## Endpoints

| Endpoint | Método | Descrição |
|---|---|---|
| `/api/health` | GET | Estado básico do serviço |
| `/api/campuses` | GET | Campi iniciais |
| `/api/chat` | POST | Chat público; exige campus, exceto pergunta sobre capacidades |
| `/api/admin/documents` | GET | Listagem administrativa |
| `/api/admin/documents` | POST | Importação de arquivo e metadados (rascunho) |
| `/api/admin/documents/{id}/publish` | POST | Indexar e publicar fonte revisada |
| `/api/admin/documents/{id}/archive` | POST | Arquivar e retirar fonte das futuras consultas |

**Exemplo de chamada pública:**

```bash
curl -s http://localhost/api/chat -H 'Content-Type: application/json' \
  -d '{"campus":"Fortaleza", "message":"Como faço para renovar meu empréstimo?"}'
```

## Restrições explícitas desta versão

A v0.3.0 é um **primeiro código executável para homologação**, não uma entrega institucional concluída. Faltam testes completos com banco e API Gemini real, registro individual de usuários administradores, rate limiting robusto, observabilidade e política operacional aprovada de tratamento dos dados de chat. Antes de abrir ao público, validar os pontos do checklist `docs/DEPLOY.md`.

- **Não há integração transacional** com SophiA, SUAP ou bases científicas pagas. O sistema apenas orienta com os documentos fornecidos.
- **Não há OCR automático**. PDFs digitalizados sem camada textual precisam de extração autorizada.
- **Não há documento ABNT específico** entre as dez fontes fornecidas; regras detalhadas de normalização dependem de incorporar e validar uma fonte adequada.
- **Não use `minuta` como norma vigente**. O regulamento de Juazeiro enviado está explicitamente marcado como minuta de 27/08/2026.
- **Modelos e custos:** Gemini 3.1 Flash-Lite + Gemini Embedding 001 no nível gratuito (sujeito a cotas, elegibilidade e alterações). A hospedagem não é necessariamente gratuita.
- **Privacidade:** na modalidade gratuita, os dados enviados à API podem ser usados pelo provedor para melhoria dos produtos. Antes de atendimento ao público, verificar LGPD e autorizações para enviar perguntas e trechos das fontes.
- **Migração de vetores:** instalações que já indexaram fontes com OpenAI precisam reindexá-las com Gemini antes de retomar o atendimento; veja `docs/MIGRACAO_GEMINI_v0.3.md`.
- As fontes disponibilizadas por terceiros (CAPES, Clarivate, Elsevier) devem ter suas permissões de uso verificadas antes da publicação institucional; o pacote não redistribui o conteúdo.

## Uso gratuito do Gemini

Não é necessário contratar a OpenAI. O projeto usa `GEMINI_CHAT_MODEL=gemini-3.1-flash-lite` e `GEMINI_EMBEDDING_MODEL=gemini-embedding-001`; as variáveis estão no `.env.example`. A Free Tier tem cotas e pode ficar temporariamente indisponível se atingidas. **Não habilite faturamento pago se quiser operar apenas dentro do plano gratuito.** Consulte os detalhes e migração em `docs/MIGRACAO_GEMINI_v0.3.md`.

## Organização

- `backend/`: API, modelos, políticas de resposta, processamento e testes.
- `frontend/`: interface pública e área administrativa.
- `seeds/`: manifesto auditado e script de atualização do manifesto.
- `scripts/`: importação administrativa em lote.
- `docs/`: auditoria documental, testes e preparação da publicação.
- `prompts/`: cópia fiel do texto do GPT original.

## Próximas tarefas de desenvolvimento

1. Validar ingestão real, recuperações e citações por campus com chaves de teste e banco de homologação.
2. Validar o fluxo de substituição transacional de documentos e melhorar a precedência normativa na recuperação.
3. Introduzir contas administrativas com perfis, trilha por usuário e recuperação de acesso segura.
4. Aplicar rate limiting por usuário/IP no proxy/serviço e limites de gasto de API, testes de segurança e métricas agregadas.
5. Fazer piloto com bibliotecários e usuários dos campi previstos, conforme o projeto de pesquisa.
