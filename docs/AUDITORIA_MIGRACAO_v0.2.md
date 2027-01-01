# Auditoria da base inicial — 12/11/2026

## Proveniência e interpretação

O responsável encaminhou integralmente as instruções configuradas no GPT Bibliobot anterior e dez PDFs. O conteúdo original das instruções foi preservado, sem reescrita, em `prompts/INSTRUCOES_GPT_ORIGINAL.txt`. A implementação usa uma política operacional revisada em `backend/app/policy.py` para incorporar controles técnicos de campus, fontes provisórias, contato inoperante e prompts maliciosos em documentos.

**Esta auditoria é técnica e preliminar.** O recebimento dos arquivos não comprova que sejam a versão normativa vigente nem que tenham licença para redistribuição irrestrita. Nenhum PDF terceiro integra o pacote de código distribuído.

## Resultado da triagem

| Fonte | Páginas | Texto extraído (aprox.) | Campus | Autoridade / ação |
|---|---:|---:|---|---|
| Regulamento Biblioteca Waldyr Diogo de Siqueira | 23 | 44.826 caracteres | Fortaleza | **Portaria 100/2023** aprova o documento; candidato a publicação após revisão do responsável |
| Regulamento Multimídia assinado | 2 | 2.549 | Fortaleza | Data de vigência declarada: 01/08/2023; candidato a publicação |
| Regulamento Biblioteca Carmem Helena Machado Guerreiro Sales | 21 | 61.423 | Juazeiro do Norte | **MINUTA consolidada de 27/08/2026**; não publicar como norma aprovada |
| Informações de empréstimo e reserva — Acopiara | 3 | 6.975 | Acopiara | Compilado de orientações; confirmar validade local antes de publicar |
| Regulamento geral Sibi — revisão 2017 | 24 | 44.783 | Geral IFCE | Confirmar relação com atos posteriores antes de marcar vigente |
| Resolução do regulamento | 1 | 0 | Geral IFCE | Arquivo digitalizado sem texto extraível; revisão visual/OCR autorizada pendentes |
| Bibliotecando — Portal CAPES | 23 | 7.879 | Geral IFCE | Material didático; conferir atualização dos serviços e direitos de uso |
| Web of Science — ferramentas CAPES 2025 | 54 | 19.401 | Geral IFCE | Material didático, com capturas e gráficos que exigem revisão visual |
| Scopus AI e ScienceDirect AI | 26 | 9.517 | Geral IFCE | Material didático; disponibilidade dos produtos pode mudar |
| ScienceDirect Freedom Collection (2024) | 19 | 1.021 | Geral IFCE | Grande parte das páginas depende de imagens; OCR/revisão necessários |

Os números indicam texto extraído automaticamente, não garantia de compreensão semântica integral. Consulte o manifesto `seeds/manifest.json`, que inclui os hashes SHA-256 completos dos PDFs efetivamente recebidos.

## Conflitos e regras mandatórias

**1. Campus antes da resposta.** Sem campus identificado, o sistema pede a identificação e não consulta o modelo; exceção apenas para perguntas sobre capacidades.

**2. Escopo por campus.** Pesquisas retornam conteúdo do campus indicado ou material geral. Documentos exclusivos de outro campus não entram na consulta.

**3. Juazeiro do Norte: minuta e contato.** O documento de 2026 está explicitamente marcado como minuta e menciona o e-mail `biblioteca.juazeiro@ifce.edu.br` (página 5); o responsável informou que esse contato não funciona. O e-mail está bloqueado no agente mesmo que apareça no texto dos PDFs. A publicação da minuta está bloqueada enquanto não for classificada como documento aprovado.

**4. Regulamentos gerais e locais.** O regulamento geral enviado é datado de 2017, enquanto Fortaleza possui portaria normativa de 2023. A prioridade informacional deve considerar campus, situação de aprovação, matéria e vigência, e não apenas similaridade semântica.

**5. Disponibilidade de obras.** O corpus não é uma fotografia do estado atual do catálogo; o agente ensina a consultar o SophiA e os terminais, não afirma que um exemplar está disponível.

**6. ABNT.** As fontes mencionam a orientação à normalização, mas não contêm uma edição integral homologada das normas ou um manual institucional detalhado. Respostas muito específicas precisarão de fontes adicionais.

**7. Fontes educacionais CAPES.** Apresentações sobre Web of Science, ScienceDirect e Scopus descrevem recursos e informações de determinadas datas. Não devem ser usadas para afirmar que determinada assinatura, funcionalidade ou autorização está vigente sem consulta ao serviço oficial.

## Fontes confirmadas nos PDFs

- Fortaleza: **Portaria Normativa 100/GAB-FOR/DG-FOR/FORTALEZA, 06/09/2023**, art. único aprova o regulamento da biblioteca.
- Juazeiro do Norte: capa **“Versão consolidada - Minuta - 27 de agosto de 2026”**.
- Multimídia de Fortaleza: **art. 13, vigência declarada 01/08/2023**.
- Regulamento Sibi 2017: **art. 21** atribui os dias e horários a cada biblioteca, que podem variar.
- Acopiara: art. 50 no compilado descreve **até dois livros por até 15 dias corridos**, com possibilidade de ajustes pelo campus (art. 51). Não generalizar essa quantidade/prazo.

## Situação da migração

- [x] Instruções do GPT original preservadas.
- [x] Dez PDFs identificados e inventariados.
- [x] Campi e assuntos classificados preliminarmente.
- [x] Avisos de minuta, contato inoperante e documentos digitalizados registrados.
- [x] Estrutura de backend e upload preparada.
- [ ] Revisão editorial da vigência de todos os documentos.
- [ ] Indexação em banco de dados de teste com chave de API própria.
- [ ] Validação das respostas e fontes com bibliotecários.
- [ ] Aprovação dos materiais de normalização ABNT ainda não enviados.

## Princípio de migração

As instruções do GPT antigo foram tratadas como **requisitos do comportamento**, não como um código que possa ser copiado diretamente para outra plataforma. Na nova aplicação, a identificação de campus e as autorizações de documentos são verificadas no servidor; não dependem exclusivamente da adesão do modelo de linguagem a um prompt.
