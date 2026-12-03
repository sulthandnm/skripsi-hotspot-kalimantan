"""Transport GitHub/Release: tidak mencetak atau menyimpan kredensial."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import tempfile
from urllib.parse import quote, urlparse
import zipfile


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1024 * 1024), b''):
            h.update(b)
    return h.hexdigest()


def git_run(args, cwd, env):
    # Jangan menampilkan stderr: pesan server tidak selalu aman untuk disalin.
    p = subprocess.run(['git', '-c', 'credential.helper=', *args], cwd=cwd,
                       env=env, capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError('Git gagal. Periksa pemilik/repo/ref, koneksi, dan izin Contents: read untuk repo privat.')
    return p.stdout.strip()


def checkout_repo(owner, repo, ref, workspace, token=None):
    if not all(re.fullmatch(r'[A-Za-z0-9_.-]+', x) and x not in ('.', '..') for x in [owner, repo]):
        raise ValueError('Isi PEMILIK dan REPOSITORI dengan nama GitHub, tanpa URL atau spasi.')
    if not ref or ref.startswith('-') or any(c.isspace() for c in ref):
        raise ValueError('ACUAN_KODE harus nama branch/tag atau SHA commit lengkap, tanpa spasi.')
    url = f'https://github.com/{owner}/{repo}.git'
    workspace = Path(workspace)
    workspace.mkdir(parents=True, exist_ok=True)
    # Folder baru setiap eksekusi: tidak menimpa perubahan kode atau hasil lama.
    folder = Path(tempfile.mkdtemp(prefix='kode_', dir=workspace))
    env = dict(os.environ, GIT_TERMINAL_PROMPT='0', GIT_LFS_SKIP_SMUDGE='1')
    for key in list(env):
        if key.startswith('GIT_TRACE'):
            env.pop(key)
    with tempfile.TemporaryDirectory(prefix='auth_') as tmp:
        if token:
            ask = Path(tmp) / 'askpass.sh'
            ask.write_text('#!/bin/sh\ncase "$1" in *Username*) printf "%s\\n" "x-access-token" ;; *) printf "%s\\n" "$SKRIPSI_TOKEN" ;; esac\n')
            ask.chmod(0o700)
            env.update(GIT_ASKPASS=str(ask), SKRIPSI_TOKEN=token)
        git_run(['init', '--quiet'], folder, env)
        git_run(['remote', 'add', 'origin', url], folder, env)
        git_run(['fetch', '--depth', '1', 'origin', ref], folder, env)
        git_run(['checkout', '--detach', 'FETCH_HEAD'], folder, env)
        commit = git_run(['rev-parse', 'HEAD'], folder, env)
    if not re.fullmatch(r'[0-9a-f]{40}', commit):
        raise RuntimeError('SHA commit tidak sah.')
    return folder, commit


def api_get(url, token=None, binary=False):
    import requests
    # Token hanya dikirim ke GitHub API, tidak ke URL masukan bebas.
    if urlparse(url).scheme != 'https' or urlparse(url).hostname != 'api.github.com':
        raise ValueError('Alamat API harus https://api.github.com.')
    headers = {'Accept': 'application/octet-stream' if binary else 'application/vnd.github+json',
               'X-GitHub-Api-Version': '2022-11-28'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    try:
        # requests menghapus Authorization ketika redirect lintas host.
        r = requests.get(url, headers=headers, timeout=(20, 180), stream=binary)
    except requests.RequestException:
        raise RuntimeError('Koneksi GitHub gagal. Periksa internet lalu ulangi; token tidak dicetak.') from None
    if r.status_code != 200:
        status = r.status_code
        r.close()
        raise RuntimeError(f'GitHub HTTP {status}. 404: repo/tag/aset atau akses; 401/403: izin/token/rate limit.')
    return r


def check_payload(path):
    with open(path, 'rb') as f:
        head = f.read(512).lstrip()
    if head.startswith(b'version https://git-lfs.github.com/spec/v1'):
        raise ValueError('Berkas adalah pointer Git LFS, bukan dataset. Unggah data sebenarnya sebagai aset Release.')
    if head.lower().startswith((b'<!doctype html', b'<html')):
        raise ValueError('Yang terunduh halaman HTML, bukan data. Periksa sumber unduhan dan akses.')
    if not head:
        raise ValueError('Berkas kosong.')


def safe_path(base, name):
    p = PurePosixPath(name)
    if p.is_absolute() or '..' in p.parts or '\\' in name or ':' in name:
        raise ValueError('Arsip memuat lokasi berkas yang tidak aman.')
    dest = (Path(base) / p).resolve()
    if not dest.is_relative_to(Path(base).resolve()):
        raise ValueError('Lokasi keluar dari folder data.')
    return dest


def validate_files(root, manifest):
    rows = []
    for rec in manifest['files']:
        p = safe_path(root, rec['path'])
        if not p.is_file():
            raise FileNotFoundError(f'Data belum lengkap: {rec["path"]}')
        check_payload(p)
        if p.stat().st_size != rec['bytes'] or sha256(p) != rec['sha256']:
            raise ValueError(f'Ukuran/checksum tidak cocok: {rec["path"]}. Gunakan pasangan manifest dan Release yang sama.')
        rows.append({'berkas': rec['path'], 'MiB': round(p.stat().st_size / 2**20, 3), 'SHA256': rec['sha256']})
    return rows


def extract_verified(archive, root, manifest):
    check_payload(archive)
    if sha256(archive) != manifest['archive']['sha256']:
        raise ValueError('Checksum ZIP berbeda. Jangan lanjut: periksa versi aset Release.')
    with zipfile.ZipFile(archive) as z:
        entries = z.infolist()
        expected = {x['path']: x['bytes'] for x in manifest['files']}
        if len(entries) != len(expected) or set(z.namelist()) != set(expected):
            raise ValueError('Isi ZIP tidak sama dengan manifest empat dataset.')
        for info in entries:
            safe_path(root, info.filename)
            if info.file_size != expected[info.filename]:
                raise ValueError('Ukuran data dalam ZIP tidak cocok.')
        for info in entries:
            dest = safe_path(root, info.filename)
            dest.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as source, dest.open('wb') as out:
                shutil.copyfileobj(source, out)
    return validate_files(root, manifest)


def download_release(owner, repo, tag, manifest, root, token=None):
    if not all(re.fullmatch(r'[A-Za-z0-9_.-]+', v) for v in [owner, repo]):
        raise ValueError('Nama pemilik/repo tidak sah.')
    meta_url = f'https://api.github.com/repos/{owner}/{repo}/releases/tags/{quote(tag, safe="")}'
    with api_get(meta_url, token) as r:
        meta = r.json()
    name = manifest['archive']['name']
    matches = [a for a in meta.get('assets', []) if a['name'] == name]
    if len(matches) != 1:
        raise ValueError(f'Aset {name} belum ada/ambigu. Unggah ZIP pada Release dengan tag {tag}.')
    asset = matches[0]
    if asset['size'] != manifest['archive']['bytes']:
        raise ValueError('Ukuran aset Release berbeda dari manifest.')
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    archive = root.parent / name
    if not archive.is_file() or sha256(archive) != manifest['archive']['sha256']:
        partial = archive.with_suffix('.part')
        try:
            with api_get(asset['url'], token, binary=True) as r, partial.open('wb') as f:
                total = 0
                for block in r.iter_content(1024 * 1024):
                    total += len(block)
                    if total > manifest['archive']['bytes']:
                        raise ValueError('Unduhan melebihi ukuran yang diharapkan.')
                    f.write(block)
            check_payload(partial)
            if sha256(partial) != manifest['archive']['sha256']:
                raise ValueError('Unduhan rusak atau versi data berbeda; checksum ZIP tidak cocok.')
            partial.replace(archive)
        finally:
            partial.unlink(missing_ok=True)
    rows = extract_verified(archive, root, manifest)
    return rows, {'release_id': meta['id'], 'tag': meta['tag_name'],
                  'asset_id': asset['id'], 'asset_name': name, 'asset_updated_at': asset['updated_at'],
                  'archive_sha256': manifest['archive']['sha256']}
