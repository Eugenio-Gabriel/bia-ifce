"""Importa fontes originais fornecidas pela equipe para a API administrativa.
Requer serviço iniciado, httpx instalado e segredo ADMIN_TOKEN no ambiente.
Todas as fontes entram como rascunho. Publicação exige revisão no painel.
"""
import argparse
import json
import os
import sys
from pathlib import Path
import httpx

ROOT=Path(__file__).resolve().parents[1]

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--source-dir',required=True,help='Pasta com os PDFs originais, fornecidos pelos responsáveis')
    parser.add_argument('--url',default='http://localhost',help='URL base da aplicação')
    args=parser.parse_args()
    token=os.environ.get('ADMIN_TOKEN','')
    if not token:
        print('Configure ADMIN_TOKEN no terminal antes de importar.',file=sys.stderr);return 2
    manifest=json.loads((ROOT/'seeds'/'manifest.json').read_text(encoding='utf-8'))
    headers={'Authorization':f'Bearer {token}'}
    imported=0
    for item in manifest:
        p=Path(args.source_dir)/item['filename']
        if not p.is_file():
            print('IGNORADO (arquivo não encontrado):',item['filename']);continue
        with p.open('rb') as stream:
            data={key:item[key] for key in ('title','campus','topic','authority_status','description')}
            res=httpx.post(args.url.rstrip('/')+'/api/admin/documents',data=data,files={'file':(p.name,stream,'application/pdf')},headers=headers,timeout=120.0)
        if res.is_success:
            imported+=1
            info=res.json()
            print('OK rascunho',info['document']['id'],item['filename'][:65],info.get('warning') or '')
        else:
            print('FALHA',res.status_code,item['filename'],res.text[:120])
    print(f'Importados {imported}/{len(manifest)}. Abra o painel para revisar/publicar fontes aprovadas.')
    return 0

if __name__=='__main__':
    raise SystemExit(main())
