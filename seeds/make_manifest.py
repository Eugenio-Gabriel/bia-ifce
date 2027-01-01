"""Gera inventário reproduzível a partir de PDFs locais, sem copiar os arquivos para o pacote."""
import json
import argparse
import hashlib
from pathlib import Path
import fitz

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = [
    ('Fortaleza_Biblioteca_Regulamento-1.docx.PDF', 'Regulamento de funcionamento da Biblioteca Waldyr Diogo de Siqueira', 'fortaleza', 'regulamento', 'aprovado', 'Portaria Normativa 100/2023, anexo aprovado'),
    ('Regulamento_Multimidia_Atualizado_assinado.pdf', 'Regulamento do Setor Multimídia — Fortaleza', 'fortaleza', 'multimidia', 'aprovado', 'Documento assinado, vigência declarada 01/08/2023'),
    ('REGULAMENTO DE FUNCIONAMENTO DA BIBLIOTECA CARMEM HELENA MACHADO GUERREIRO SALES – IFCE CAMPUS JUAZEIRO DO NORTE (Versão Consolidada).docx.pdf', 'Regulamento da Biblioteca Carmem Helena Machado Guerreiro Sales (minuta)', 'juazeiro do norte', 'regulamento', 'minuta', 'MINUTA 27/08/2026: não assumir aprovação ou vigência'),
    ('INFORMAÇÕES DA BIBLIOTECA DE ACOPIARA BiblioBot.pdf', 'Informações de empréstimo, renovação e reserva — Acopiara', 'acopiara', 'emprestimos', 'nao_verificado', 'Compilado de artigos; verificar conflito, datas e atualização antes de publicar'),
    ('Regulamento Bibliotecas versão final revista 11_12_2017.pdf', 'Regulamento geral do Sistema de Bibliotecas IFCE — versão 2017', 'geral', 'regulamento', 'nao_verificado', 'Documento de 2017: confirmar vigência e vínculo com resolução mais recente'),
    ('Resolução Regulamento Bibliotecas IFCE.pdf', 'Resolução do Regulamento das Bibliotecas', 'geral', 'normativa', 'nao_verificado', 'Digitalização sem texto selecionável; leitura/OCR e conferência antes de publicar'),
    ('BIBLIOTECANDO_MEC_CAPES.pdf', 'Bibliotecando: explorando o Portal de Periódicos da CAPES', 'geral', 'pesquisa', 'material_didatico', 'Slides com imagens e informações temporais; revisar periodicamente'),
    ('Portal da CAPES - Ferramentas WoS GERAL 2025REV.pdf', 'Web of Science e ferramentas Clarivate — Portal CAPES 2025', 'geral', 'pesquisa', 'material_didatico', 'Informações da apresentação 2025; detalhes de contratos podem variar'),
    ('Scopus AI_ScienceDirectAI_Port_Capes.pdf', 'Scopus AI e ScienceDirect AI no Portal CAPES', 'geral', 'pesquisa', 'material_didatico', 'Material de treinamento; checar disponibilidade e licenciamento'),
    ('CAPES_ScienceDirect_Freedom Collection_Mar_24.pdf', 'ScienceDirect Freedom Collection — março 2024', 'geral', 'pesquisa', 'material_didatico', 'PDF predominantemente baseado em imagens; extrair conteúdo antes de publicar'),
]

def create(source: Path):
    items=[]
    for fn,title,campus,topic,authority,description in MANIFEST:
        path=source/fn
        if not path.is_file():
            items.append({'filename':fn,'title':title,'campus':campus,'topic':topic,'authority_status':authority,'description':description,'present':False})
            continue
        raw=path.read_bytes()
        with fitz.open(stream=raw,filetype='pdf') as pdf:
            pages=len(pdf); counts=[len(p.get_text().strip()) for p in pdf]
        items.append({
            'filename':fn,'title':title,'campus':campus,'topic':topic,
            'authority_status':authority,'description':description,
            'present':True,'sha256':hashlib.sha256(raw).hexdigest(),
            'pages':pages,'extractable_characters':sum(counts),
            'pages_with_less_than_100_chars':sum(n<100 for n in counts),
            'needs_ocr_or_visual_review':sum(counts)<100 or sum(n<100 for n in counts)>pages*.65,
            'auto_publish_safe':authority=='aprovado',
        })
    (ROOT/'seeds'/'manifest.json').write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding='utf-8')
    return items

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--source-dir',required=True, help='Pasta contendo os PDFs originais')
    args=parser.parse_args()
    items=create(Path(args.source_dir))
    print('Inventário criado: ',len(items),'itens')
    for x in items:
        print(x['filename'][:50],x.get('extractable_characters'),x.get('needs_ocr_or_visual_review'))
