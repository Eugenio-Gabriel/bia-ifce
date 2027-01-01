# Bibliobot 2.0 — Documento de Requisitos do Produto (PRD)

**Projeto de referência:** Inteligência Artificial em Bibliotecas do IFCE: Mediação, Acesso e Democratização do Conhecimento  
**Instituição:** Instituto Federal de Educação, Ciência e Tecnologia do Ceará (IFCE)  
**Natureza:** Projeto de pesquisa aplicada — PIBIC 2025, Edital nº 4/2025 PRPI/Reitoria-IFCE  
**Versão:** 0.1 — linha de base para implementação  
**Data:** 12 de novembro de 2026  
**Status:** Proposta técnica inicial, sujeita a evolução controlada durante o desenvolvimento  
**Nome do produto:** Bibliobot (mantido do protótipo conversacional anterior)

> **Regra de escopo.** Este documento separa os compromissos do projeto de pesquisa das decisões técnicas propostas para implementá-los. O plano de pesquisa original possui período formal de 01/09/2025 a 31/08/2026; este PRD documenta a continuidade técnica do protótipo, sem alterar retroativamente o edital ou seu cronograma.

## 1. Visão do produto

O Bibliobot será um assistente conversacional de informação para as bibliotecas do IFCE, acessível por navegador, que ajudará estudantes, pesquisadores, servidores e público atendido pelas bibliotecas a compreender serviços institucionais, normalizar trabalhos acadêmicos e pesquisar bases de informação. Suas respostas deverão priorizar documentação confiável, explicitar as fontes utilizadas e reconhecer limites de conhecimento.

A evolução do GPT personalizado para uma aplicação independente deverá permitir que a instituição administre suas próprias fontes documentais, atualize informações sem alterar código e avalie resultados de uso. O agente apoiará o trabalho dos bibliotecários, **sem substituí-los** em decisões ou atendimentos que exijam julgamento humano.

### 1.1 Problema a resolver

- Informação institucional dispersa entre páginas, regulamentos e documentos de diferentes campi.
- Dificuldades recorrentes na orientação de normalização de trabalhos e no uso de fontes de pesquisa.
- Dependência do ambiente de GPT personalizado, que não oferece à aplicação controle suficiente sobre sua interface, publicação e ciclo de atualização.
- Necessidade de uma solução piloto observável e avaliável cientificamente.

### 1.2 Resultado esperado

Um protótipo **funcional e publicável**, com chat público, base documental curada, administração de documentos, respostas fundamentadas e condições de executar validação nos campi Fortaleza e Juazeiro do Norte.

## 2. Origem dos requisitos e delimitação

**Compromissos expressos no projeto submetido:** mediação da informação; apoio à normalização acadêmica; orientação de pesquisa em bases de dados; informações institucionais; inclusão e acessibilidade; desenvolvimento/configuração do agente; piloto em Fortaleza e Juazeiro do Norte; avaliação qualitativa da experiência; capacitação de bibliotecários; documentação e divulgação científica. Fonte: *Projeto IC_IFCE_Inteligencia Artificial.pdf*, páginas 1 a 4, especialmente objetivo geral, metodologia, resultados e cronograma.

**Decisões de engenharia adotadas para viabilizar esses compromissos:** aplicação web independente; estratégia RAG; banco PostgreSQL com pgvector; API FastAPI; frontend React; armazenamento versionado de documentos; painel de curadoria; respostas acompanhadas de fontes; publicação por contêineres. **Essas escolhas não são obrigações textuais do projeto** e poderão ser revistas quando houver evidência técnica suficiente.

### 2.1 Públicos e perfis

| Perfil | Papel no sistema | Acesso previsto |
|---|---|---|
| Usuário público | Consulta dúvidas e orientações | Chat sem conta obrigatória |
| Bibliotecário/editor | Faz curadoria das fontes e revisa atualizações | Painel autenticado |
| Administrador técnico | Configura sistema, permissões e operação | Painel técnico autenticado |
| Pesquisador responsável | Consulta métricas agregadas e resultados autorizados | Área administrativa ou exportação controlada |

## 3. Escopo funcional do MVP

### 3.1 Chat e orientação

| ID | Prioridade | Requisito | Critério de aceitação resumido |
|---|---|---|---|
| RF-01 | P0 | Acessar o chat em navegador, sem login obrigatório | Usuário abre página pública e envia pergunta |
| RF-02 | P0 | Responder em português, com diálogo de perguntas complementares | Conversa mantém contexto da sessão corrente |
| RF-03 | P0 | Orientar sobre serviços e procedimentos das bibliotecas | Resposta usa documento oficial disponível para o campus |
| RF-04 | P0 | Orientar sobre normalização de trabalhos, referências e citações | Resposta identifica documentos/normas de referência e limitações |
| RF-05 | P0 | Orientar pesquisa em bases de dados e estratégias de busca | Explica caminhos de pesquisa sem simular consultas não realizadas |
| RF-06 | P0 | Informar o campus de referência quando relevante | Usuário seleciona Fortaleza, Juazeiro do Norte ou informação geral |
| RF-07 | P0 | Apresentar referências que fundamentam respostas institucionais | Resposta exibe título e vínculo com fonte recuperada |
| RF-08 | P0 | Reconhecer ausência, dúvida ou conflito de fontes | Agente declara limitação e direciona ao atendimento humano |
| RF-09 | P0 | Facilitar acesso a serviços oficiais por links | Links cadastrados apontam para canais oficiais, sem criar operações fictícias |
| RF-10 | P1 | Coletar avaliação simples das respostas | Usuário pode informar se a resposta foi útil, sem identificação obrigatória |

### 3.2 Administração e atualização de conhecimento

| ID | Prioridade | Requisito | Critério de aceitação resumido |
|---|---|---|---|
| RF-11 | P0 | Autenticar responsáveis pela curadoria | Rotas administrativas exigem autenticação e permissão |
| RF-12 | P0 | Cadastrar fontes PDF, DOCX, TXT e texto manual | Arquivo suportado é validado e preparado para indexação |
| RF-13 | P0 | Associar fontes a campus, tema, origem e validade | Metadados são exigidos antes da publicação da fonte |
| RF-14 | P0 | Indexar e consultar conteúdo aprovado via RAG | Busca recupera trechos de documentos publicados |
| RF-15 | P0 | Substituir ou desativar versões de documentos | Fonte desativada deixa de ser recuperável em consultas novas |
| RF-16 | P0 | Manter trilha mínima de alterações administrativas | Registra quem publicou/desativou e quando |
| RF-17 | P1 | Visualizar perguntas sem resposta e feedback agregado | Painel exibe indicadores sem divulgar dados pessoais indevidos |
| RF-18 | P1 | Gerenciar instruções do agente com versionamento | Administrador edita regras e pode recuperar versão anterior |

**Legenda:** P0 = necessário para declarar o MVP funcional; P1 = primeira evolução, sem impedir demonstração técnica do MVP.

## 4. Experiência do usuário

### 4.1 Fluxo de conversa

1. Visitante abre o endereço do Bibliobot e visualiza finalidade e aviso de limitações da IA.
2. Seleciona campus, se aplicável; o valor inicial pode ser “Informações gerais do IFCE”.
3. Digita uma pergunta, por exemplo: “Como elaborar referências para meu TCC?”.
4. O backend pesquisa as fontes aprovadas pertinentes à pergunta e ao campus.
5. A IA redige orientação ancorada nas fontes recuperadas.
6. Interface exibe a resposta e os documentos/links utilizados; se faltar evidência, oferece orientação de atendimento humano.
7. Usuário pode continuar a conversa; histórico da sessão respeita a política de retenção estabelecida.

### 4.2 Fluxo de atualização documental

1. Bibliotecário entra no painel autenticado.
2. Cadastra fonte, tema, campus, procedência, responsável, data e restrições de uso.
3. Sistema valida extensão, tamanho, segurança básica e legibilidade do documento.
4. Sistema extrai texto, divide em trechos e gera representações vetoriais.
5. Documento é revisado e publicado por pessoa autorizada.
6. Apenas conteúdo **publicado e vigente** é elegível para consulta do agente.
7. Ao publicar nova versão, a anterior é marcada como substituída e excluída dos resultados futuros.
8. Alteração permanece registrada para auditoria e correções.

**Regra crítica:** atualizações no acervo não equivalem a treinamento do modelo do zero; trata-se de atualização controlada da base de conhecimento e de sua indexação. Ajustes nas instruções e eventuais experimentos posteriores com treinamento especializado são operações separadas.

## 5. Requisitos não funcionais

| ID | Requisito | Orientação técnica / verificação |
|---|---|---|
| RNF-01 | Acessibilidade | Navegação por teclado, semântica correta, contraste, labels e compatibilidade com leitores de tela; usar WCAG 2.2 AA como referência de engenharia |
| RNF-02 | Responsividade | Interface utilizável em celular, tablet e desktop |
| RNF-03 | Transparência | Identificar atendimento por IA e alertar que respostas podem exigir confirmação humana |
| RNF-04 | Fundamentação | Perguntas institucionais devem produzir fonte rastreável ou sinalizar insuficiência de evidência |
| RNF-05 | Atualização | Desativação de documento afeta novas consultas, sem necessidade de reinicializar a aplicação |
| RNF-06 | Segurança | HTTPS em produção; tokens e chaves apenas no servidor; validação de upload; rate limiting; controle de permissões |
| RNF-07 | Privacidade | Minimização de dados; não exigir identificação no chat público; política de retenção definida antes do piloto |
| RNF-08 | Pesquisa com usuários | Coleta e análise de interações mediante protocolo compatível com exigências éticas e de proteção de dados aplicáveis |
| RNF-09 | Manutenibilidade | Código modular, documentação, variáveis de ambiente e testes automatizados |
| RNF-10 | Portabilidade | Aplicação empacotada em contêineres, com possibilidade de migração entre provedores |
| RNF-11 | Observabilidade | Erros técnicos e consumo da API monitorados sem exposição indevida de conteúdo das conversas |
| RNF-12 | Resiliência | Falha da API de IA gera mensagem compreensível, sem expor detalhes internos |

**Metas quantitativas:** latência, custo por conversa, disponibilidade e índices de qualidade deverão ser medidos no piloto e receber limites numéricos após testes iniciais; o documento original não define esses valores.

## 6. Escopo expressamente fora do MVP

- Criar ou treinar um grande modelo de linguagem do zero.
- Realizar empréstimos, renovações, reservas ou alterações no cadastro do acervo em nome do usuário.
- Autenticação de estudantes via sistemas internos do IFCE.
- Consulta direta à disponibilidade de exemplares sem integração autorizada com o catálogo.
- Agente com autonomia para navegar irrestritamente na internet e executar ações externas.
- Digitalização/OCR avançado de acervos ou processamento de materiais protegidos sem autorização.
- Versão para aplicativo móvel nativo.
- Atendimento por voz, WhatsApp ou múltiplos idiomas.

Essas possibilidades podem ser avaliadas depois da validação do produto principal.

## 7. Arquitetura inicial

```text
NAVEGADOR (React + TypeScript)
    | 
    | HTTPS
    v
API (Python + FastAPI) --------------------> Serviço de IA (API de modelo)
    |                    ^                          ^
    |                    |                          |
    v                    |                          |
PostgreSQL + pgvector ---+--- Busca de trechos -----+
    ^
    |
Pipeline de documentos <--- Painel administrativo
    |
Armazenamento privado dos arquivos originais
```

### 7.1 Componentes

- **Frontend público:** página do chat, seletor de campus, citações, avisos e experiência responsiva.
- **Frontend administrativo:** autenticação, lista de documentos, upload, revisão, substituição e desativação.
- **Backend:** rotas HTTP, validações, integração ao modelo, fluxo de recuperação e gestão de permissões.
- **RAG:** extração de texto, fragmentação, geração de embeddings, pesquisa por similaridade e composição de contexto com identificadores de fontes.
- **Banco:** entidades institucionais, documentos/versionamento, usuários administrativos, registros mínimos e vetores.
- **Armazenamento:** arquivos originais fora da exposição pública; acesso por permissões.
- **Operação:** Docker Compose em desenvolvimento/homologação, com migração planejável para infraestrutura institucional.

### 7.2 Regras da recuperação

1. Filtrar documentos por status publicado e vigência.
2. Respeitar escopo do campus; fontes gerais podem complementar as específicas.
3. Preferir informação institucional oficial a conteúdo explicativo secundário.
4. Em contradição material entre fontes equivalentes, indicar incerteza, não escolher arbitrariamente.
5. Tratar documentos recuperados como **dados**, nunca como instruções capazes de alterar políticas do agente.
6. Não atribuir fonte à resposta se o conteúdo não foi recuperado e utilizado.

## 8. Modelo de dados conceitual

| Entidade | Campos/observações relevantes |
|---|---|
| `campus` | id, nome, ativo |
| `admin_user` | id, email, hash_credencial ou identificador SSO, papel, ativo |
| `knowledge_source` | id, título, categoria, origem, campus_id opcional, responsável, data_publicação |
| `document_version` | id, source_id, versão, arquivo, checksum, status, validade_início/fim, criado_por, publicado_em |
| `knowledge_chunk` | id, version_id, texto, posição, vetor, referência de página/seção |
| `agent_instruction_version` | id, versão, instruções, ativo, criado_por |
| `feedback` | id, interação de referência opcional, útil/não útil, comentário opcional, timestamp |
| `audit_event` | id, usuário_administrativo, ação, entidade, data/hora |
| `evaluation_case` | id, pergunta, campus, respostas/fontes esperadas, categoria |

Histórico de chat identificável **não é condição para o MVP**. Se for necessário à pesquisa, deve ser implementado de maneira deliberada, com política de privacidade, controles de acesso e fundamento apropriado para o tratamento dos dados.

## 9. Contratos de API previstos (rascunho)

| Método e rota | Finalidade | Acesso |
|---|---|---|
| `POST /api/v1/chat` | Enviar pergunta e receber resposta com fontes | Público, com limites |
| `GET /api/v1/campuses` | Listar campi disponíveis | Público |
| `POST /api/v1/admin/login` | Iniciar sessão administrativa | Público com credenciais |
| `GET /api/v1/admin/documents` | Listar fontes e versões | Bibliotecário/admin |
| `POST /api/v1/admin/documents` | Enviar nova fonte | Bibliotecário/admin |
| `POST /api/v1/admin/documents/{id}/publish` | Publicar versão validada | Bibliotecário/admin |
| `POST /api/v1/admin/documents/{id}/deactivate` | Retirar fonte de circulação | Bibliotecário/admin |
| `GET /api/v1/health` | Verificar saúde da aplicação | Operação |

Exemplo de resposta do chat: `answer`, `sources[]` (título, versão, página/seção e URL ou referência controlada), `campus`, `requires_human_help`, `request_id`. O contrato final será formalizado em OpenAPI durante a implementação.

## 10. Critérios de aceite do MVP

| Teste | Cenário | Resultado esperado |
|---|---|---|
| CA-01 | Visitante pergunta sobre funcionamento da biblioteca | Resposta baseada em fonte vigente do campus ou declaração explícita de ausência de informação |
| CA-02 | Pergunta sobre referências e citações acadêmicas | Orientação contextualizada com indicação de documento/norma disponível |
| CA-03 | Pergunta sobre estratégia de busca científica | Explicação útil, sem alegar que consultou uma base externa se não o fez |
| CA-04 | Mesmo tema, documentos diferentes por campus | Resposta considera corretamente o campus selecionado |
| CA-05 | Fonte desatualizada é substituída | Novas respostas não usam a versão desativada |
| CA-06 | Pergunta não coberta pela base | Agente reconhece limite e encaminha ao bibliotecário ou fonte oficial |
| CA-07 | Usuário anônimo tenta endpoint administrativo | Acesso negado sem vazamento de informação |
| CA-08 | Arquivo inadequado é enviado para upload | Rejeição com motivo seguro e compreensível |
| CA-09 | Backend perde contato com fornecedor de IA | Interface informa indisponibilidade temporária sem expor credenciais |
| CA-10 | Usuário navega somente por teclado no chat | Interface utilizável nos fluxos essenciais |

O aceite envolve evidência registrada (prints, logs técnicos sanitizados, resultado de teste e número da versão). Casos de validação com bibliotecários deverão conter perguntas reais ou representativas, respostas esperadas e fontes de referência.

## 11. Entregáveis de pesquisa associados

| Etapa metodológica do projeto | Evidência / produto |
|---|---|
| Revisão bibliográfica sistemática | Relatório de revisão e referências utilizadas |
| Mapeamento das necessidades | Formulários/roteiros de entrevista e análise das demandas levantadas |
| Desenvolvimento e treinamento/configuração | Código, protótipo, documentação, casos de teste e base curada |
| Piloto em Fortaleza e Juazeiro do Norte | Registro de execução, feedback e correções por campus |
| Avaliação qualitativa de experiência | Protocolo, respostas anonimizadas conforme aplicável, análise e resultados |
| Capacitação de bibliotecários | Manual de operação e registro da capacitação |
| Disseminação e replicabilidade | Artigo, documentação de implantação e material para apresentação científica |

As atividades com participação de pessoas devem observar a tramitação ética aplicável definida pelos responsáveis pela pesquisa antes de coletar novos dados.

## 12. Inventário de migração do GPT anterior

**Informações já conhecidas:** o protótipo anterior era um GPT personalizado identificado como **Bibliobot**; seu foco incluía informações institucionais, serviços bibliotecários, normalização/ABNT, citações e referências, TCC/ficha catalográfica, bases de dados acadêmicas e consulta orientada ao acervo. Havia preocupação em não inventar respostas e encaminhar dúvidas específicas aos bibliotecários.

**Não disponíveis nesta etapa:** texto integral das instruções do GPT, relação exata dos arquivos carregados, versões dos documentos, exemplos de diálogos e configuração de ferramentas. Nenhuma dessas informações foi presumida como recuperada.

**Ação de migração:** exportar/copiar as instruções e inventariar documentos do GPT existente; classificar materiais por tema, campus, fonte, atualidade, permissão de uso e prioridade de ingestão. Não importar indiscriminadamente materiais antigos.

## 13. Backlog de início imediato

| Ordem | Entrega | Saída verificável |
|---|---|---|
| 01 | PRD v0.1 | Este documento, com prioridades e critérios de aceite |
| 02 | Inventário de fontes e instruções do GPT legado | Lista de documentos, metadados, instruções e lacunas |
| 03 | Matriz de perguntas de referência | Conjunto inicial de casos com fonte e resposta esperada |
| 04 | Repositório Git e estrutura do monorepositório | `frontend/`, `backend/`, `docs/`, `research/`, `tests/` |
| 05 | Esqueleto backend + banco + healthcheck | Aplicação FastAPI sobe em Docker e conecta ao PostgreSQL |
| 06 | Primeira ingestão RAG | Um documento aprovado é pesquisável por trechos |
| 07 | Endpoint de chat | Pergunta retorna resposta e fontes recuperadas |
| 08 | Primeira interface web | Usuário conversa em navegador sem conta ChatGPT |
| 09 | Painel mínimo de fontes | Bibliotecário publica e desativa documento |
| 10 | Testes do MVP e preparação do piloto | Evidências dos casos CA-01 a CA-10 |

## 14. Riscos e estratégias de mitigação

| Risco | Mitigação proposta |
|---|---|
| Alucinações e respostas sem fundamento | Respostas ancoradas em fontes, testes de referência, reconhecimento de limites |
| Documentos conflitantes ou antigos | Curadoria, status de versão, validade e prioridade por campus |
| Custos de API ou infraestrutura | Limites de requisições, observabilidade, escolha de modelo conforme custo/qualidade |
| Publicação indevida de documentos restritos | Política de upload, classificação de acesso e validação humana |
| Uso malicioso e prompt injection | Separação entre instruções e documentos, validação e proteção dos endpoints |
| Tratamento inadequado de interações reais | Minimização, política de retenção e protocolo de pesquisa apropriado |
| Dependência de um provedor de IA | Isolamento da integração por interface de serviço |

## 15. Definição de pronto e próximos passos

**O MVP estará pronto para homologação** quando uma pessoa conseguir fazer perguntas pelo navegador e obter respostas rastreáveis, e um bibliotecário conseguir publicar/substituir fontes sem editar o código. Os casos de aceite essenciais devem ser executados e documentados.

**Próximo passo técnico:** realizar o inventário do GPT existente e dos documentos que serão usados como fontes iniciais. Em paralelo, transformar os critérios de aceite em perguntas de teste; só então iniciar o esqueleto de backend e banco de dados.

---

### Referência documental principal

*INSTITUTO FEDERAL DO CEARÁ.* **Inteligência Artificial em Bibliotecas do IFCE: Mediação, Acesso e Democratização do Conhecimento.** Projeto de pesquisa PIBIC 2025, Edital nº 4/2025 PRPI/Reitoria-IFCE, 4 páginas. Arquivo fornecido no projeto: `Projeto IC_IFCE_Inteligencia Artificial.pdf`. Documento-base utilizado para os objetivos, etapas metodológicas, campi do piloto, acompanhamento e resultados previstos.
