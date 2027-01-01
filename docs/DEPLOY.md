# Implantação e passagem para ambiente público

## Desenvolvimento / homologação

1. Definir máquina Linux com Docker Engine e Compose, acesso às imagens de contêiner e API Gemini.
2. Criar `.env` a partir de `.env.example`. Gerar duas credenciais longas e independentes para DB e administração.
3. Configurar `GEMINI_API_KEY` no ambiente backend, não em arquivos versionados ou no JavaScript.
4. Executar `docker compose up -d --build` e `docker compose ps`.
5. Visitar `http://localhost`, selecionar campus e testar a exceção “O que você pode fazer?”.
6. Importar fontes pelo painel ou script e publicar somente as revisadas. Cada publicação chamará a API Gemini de embeddings e consumirá cota gratuita; não haverá cobrança caso o projeto permaneça no Free Tier elegível.
7. Testar respostas e citações por campus; confirmar que a aplicação não recomenda o contato de Juazeiro marcado como inoperante.

## Implantação em domínio real

1. Preparar DNS do nome institucional aprovado apontando para o IP da máquina, por exemplo `bibliobot.seudominio.br`.
2. Alterar `APP_DOMAIN` no `.env` para o domínio **sem** prefixo `http://`.
3. Disponibilizar portas TCP 80 e 443, mantendo a porta 5432 do PostgreSQL inacessível à Internet.
4. Reiniciar containers; Caddy solicitará/renovará certificado HTTPS automaticamente, se o DNS e a rede estiverem corretos.
5. Configurar logs, monitoramento de saúde e alertas, backup regular do volume `postgres_data` e `private_uploads` e teste de restauração.
6. Definir controle da modalidade gratuita e limites de uso da API, além de proteção antiabuso e política de retenção.
7. Validar LGPD, termos de uso, informação de tratamento de dados e autorização da instituição para o piloto público.

## Bloqueios antes de operação institucional de produção

- [ ] Teste end-to-end com banco PostgreSQL + pgvector, API de embeddings e geração reais.
- [ ] Proteção contra abuso de chatbot público (limites de requisições, detecção de uso anormal, cotas/orçamento).
- [ ] Autenticação por usuário administrador individual, e papéis de bibliotecário/editor e administrador.
- [ ] Trilha de auditoria vinculada a um usuário real (atualmente registra apenas operações com token compartilhado).
- [ ] Substituição versionada e reconciliação de documentos administrativos.
- [ ] Validação de malware/antivírus no upload, tratamento de PDFs malformados, limites de CPU/memória.
- [ ] Políticas de acesso e direitos autorais para arquivos de terceiros, especialmente slides comerciais.
- [ ] Avaliação de acessibilidade com pessoas usuárias de tecnologias assistivas.
- [ ] Revisão e homologação do conteúdo normativo por campus e da consistência das fontes.
- [ ] Política de privacidade e retenção aprovada; pesquisa com seres humanos conforme avaliação ética aplicável.

**Status:** protótipo técnico pronto para executar em homologação após configuração; **não implantado** por este pacote.

## Observações para versão Gemini (v0.3)

- Usar projeto Google AI Studio **Free Tier**, conferir a disponibilidade e não habilitar faturamento pago para evitar cobranças.
- Chave `GEMINI_API_KEY` apenas no backend. Modelos definidos em `GEMINI_CHAT_MODEL` e `GEMINI_EMBEDDING_MODEL`.
- Documentos já indexados com OpenAI devem ser reindexados via `python -m app.reindex --apply` antes de retornar o chat ao público.
- A API Gemini Free Tier pode usar dados transmitidos para melhorias de produtos: verificar consentimento/base legal, direitos sobre documentos e privacidade antes do piloto.
- Confirmar cota real em https://aistudio.google.com/ e seguir `docs/MIGRACAO_GEMINI_v0.3.md`.
