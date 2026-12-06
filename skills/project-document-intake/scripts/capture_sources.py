"""Preserve a supplied file packet with byte hashes; no extraction or database writes."""
import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import shutil


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def capture(sources, out, captured, kind):
    date.fromisoformat(captured)
    out = Path(out).resolve()
    records = []
    for source in sources:
        source = Path(source).resolve(strict=True)
        if not source.is_file():
            raise ValueError(f'Not a file: {source}')
        records.append({'file': source.name, 'original_path': str(source),
                        'bytes': source.stat().st_size, 'sha256': digest(source)})
    if any(r['file'].casefold() == 'manifest.json' for r in records):
        raise ValueError('MANIFEST.json is reserved; use a separate source folder')
    if len({r['file'].casefold() for r in records}) != len(records):
        raise ValueError('Duplicate target filenames; choose separate topic folders')
    manifest = out / 'MANIFEST.json'
    if manifest.exists():
        old = json.loads(manifest.read_text(encoding='utf-8'))
        expected = {r['file']: r['sha256'] for r in records}
        actual = {r['file']: r['sha256'] for r in old['files']}
        if expected != actual:
            raise ValueError('Existing manifest differs; preserve it and use a new capture')
        for r in old['files']:
            if digest(out / r['file']) != r['sha256']:
                raise ValueError('Existing preserved source drifted; no overwrite')
        return {'status': 'reused_unchanged', 'manifest': str(manifest), 'files': len(records)}
    # Preflight the complete packet before copying any files.
    for r in records:
        target = out / r['file']
        if target.exists() and digest(target) != r['sha256']:
            raise ValueError(f'Existing target differs: {target}')
    out.mkdir(parents=True, exist_ok=True)
    for r in records:
        source, target = Path(r['original_path']), out / r['file']
        if not target.exists():
            shutil.copy2(source, target)
        if digest(source) != r['sha256'] or digest(target) != r['sha256']:
            raise ValueError('Source changed during capture or copy hash differs; preserve and inspect')
    data = {'captured': captured, 'kind': kind, 'files': records,
            'scope': 'Byte-preserved supplied files; not author authentication, semantic review or email MIME association.'}
    with manifest.open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    return {'status': 'captured', 'manifest': str(manifest), 'files': len(records)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', action='append', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--captured', required=True)
    parser.add_argument('--kind', required=True)
    args = parser.parse_args()
    print(json.dumps(capture(args.source, args.out, args.captured, args.kind)))


if __name__ == '__main__':
    main()
