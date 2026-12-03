"""Buat ZIP dan manifest lokal; tidak mengunggah apa pun ke GitHub.

Contoh dari root repo:
python tools/siapkan_data.py --data-root data/processed --version data-v2 --output ../paket_data_v2
Salin manifest.json hasil ke data/manifest.json setelah meninjau data.
"""
from pathlib import Path
import argparse
import hashlib
import json
import re
import zipfile


def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--data-root',type=Path,required=True)
    ap.add_argument('--version',required=True)
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--config',type=Path,default=Path('config.json'))
    args=ap.parse_args()
    if not re.fullmatch(r'data-v[0-9]+', args.version):
        raise ValueError('Versi contoh: data-v2.')
    cfg=json.loads(args.config.read_text(encoding='utf-8'))
    args.output.mkdir(parents=True,exist_ok=True)
    archive=args.output/f'data_preprocessing_{args.version.removeprefix("data-")}.zip'
    manifest=args.output/'manifest.json'
    if archive.exists() or manifest.exists():
        raise FileExistsError('Gunakan folder output baru agar versi lama tidak tertimpa.')
    records=[]
    for key in ['precipitation','hotspot_points','dmi','nino34']:
        rel=cfg['files'][key]
        p=(args.data_root/rel).resolve()
        if not p.is_relative_to(args.data_root.resolve()) or not p.is_file():
            raise ValueError(f'Berkas tidak sah/tidak ada: {key}')
        records.append({'variable':key,'path':rel,'bytes':p.stat().st_size,'sha256':digest(p)})
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for row in records: z.write(args.data_root/row['path'],row['path'])
    manifest.write_text(json.dumps({'schema_version':1,'dataset_version':args.version,
        'archive':{'name':archive.name,'bytes':archive.stat().st_size,'sha256':digest(archive)},
        'files':records},indent=2),encoding='utf-8')
    print('ZIP:',archive,'\nManifest:',manifest)
    print('Belum diunggah. Tinjau struktur/satuan/periode, perbarui manifest repo, lalu buat Release baru.')


if __name__=='__main__': main()
