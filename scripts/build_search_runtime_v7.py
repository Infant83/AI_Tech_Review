"""Bind the v7 search runtime to four exact, independently printed members.

The publisher imports read-only validation; it never regenerates runtime assets.
Only an explicit local --write creates the committed bundle and its manifest.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = 'scripts/public_assets/site-search-runtime-v7.js'
MANIFEST = 'scripts/search-runtime-bundle-v7.json'
PRINT_MANIFEST = 'scripts/print-only-listing-assets.json'
MEMBERS = (
    'scripts/public_assets/minisearch.js',
    'scripts/public_assets/site-search-core.js',
    'scripts/public_assets/site-search-wire-v3.js',
    'scripts/public_assets/site-search-binary-v7.js',
)
HEADER = b'/* ATRL search v7 */\n'
FOOTER = b'\n;\n'


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _canonical(value: dict) -> bytes:
    return (json.dumps(value, ensure_ascii=True, indent=2) + '\n').encode('utf-8')


def _read(root: Path, relative: str) -> bytes:
    path = root / relative
    if path.is_symlink() or not path.is_file() or root.resolve() not in path.resolve().parents:
        raise ValueError('Search bundle input must be a repository regular file: ' + relative)
    return path.read_bytes()


def _derive(repo_root: Path) -> tuple[bytes, dict]:
    root = Path(repo_root)
    printed_raw = _read(root, PRINT_MANIFEST)
    printed = json.loads(printed_raw)
    if (printed.get('tool') != 'Terser' or printed.get('tool_version') != '5.44.1'
            or printed.get('compression') is not False or printed.get('mangling') is not False):
        raise ValueError('Unverified search member printer')
    entries = {row['output']: row for row in printed['files']}
    if len(entries) != len(printed['files']):
        raise ValueError('Duplicate printed member registration')
    provenance_path = 'scripts/public_assets/minisearch-provenance.json'
    provenance_raw = _read(root, provenance_path)
    vendor = json.loads(provenance_raw)
    if vendor['library'] != {'name': 'MiniSearch', 'version': '7.2.0', 'license': 'MIT'}:
        raise ValueError('Unexpected MiniSearch provenance')
    if vendor['license']['file'] != 'minisearch-LICENSE.txt':
        raise ValueError('Unexpected MiniSearch license file')
    license_path = 'scripts/public_assets/minisearch-LICENSE.txt'
    license_raw = _read(root, license_path)
    if _sha(license_raw) != vendor['license']['sha256']:
        raise ValueError('MiniSearch license changed')
    body = bytearray(HEADER)
    members = []
    for order, relative in enumerate(MEMBERS, 1):
        raw = _read(root, relative)
        digest = _sha(raw)
        if order == 1:
            if digest != vendor['output']['sha256'] or len(raw) != vendor['output']['bytes']:
                raise ValueError('Vendored MiniSearch member changed')
            source, source_digest = relative, digest
        else:
            entry = entries.get(relative)
            source = relative.removesuffix('.js') + '.source.js'
            source_raw = _read(root, source)
            source_digest = _sha(source_raw)
            if (not entry or entry.get('source') != source or entry.get('semantic_AST_equivalent') is not True
                    or entry.get('source_sha256') != source_digest or entry.get('output_sha256') != digest
                    or entry.get('source_bytes') != len(source_raw) or entry.get('output_bytes') != len(raw)):
                raise ValueError('Printed search member/source binding changed: ' + relative)
        separator = f'\n;/*{order}*/\n'.encode('ascii')
        body.extend(separator)
        start = len(body)
        body.extend(raw)
        members.append({'order': order, 'path': relative, 'source': source,
                        'source_sha256': source_digest, 'sha256': digest, 'bytes': len(raw),
                        'start': start, 'end': len(body), 'separator_sha256': _sha(separator)})
    body.extend(FOOTER)
    raw = bytes(body)
    manifest = {
        'version': 1, 'format': 'atrl-search-runtime-v7-exact-members',
        'method': 'Exact bytes in member order with fixed ASCII header/separators/footer; no rewriting, eval, compression or mangling.',
        'output': OUTPUT, 'sha256': _sha(raw), 'bytes': len(raw),
        'header_sha256': _sha(HEADER), 'footer_sha256': _sha(FOOTER),
        'member_count': len(MEMBERS), 'members': members,
        'print_manifest': {'path': PRINT_MANIFEST, 'sha256': _sha(printed_raw)},
        'vendor_provenance': {'path': provenance_path, 'sha256': _sha(provenance_raw)},
        'license': {'path': license_path, 'sha256': _sha(license_raw), 'license': 'MIT'},
        'runtime_api': {'MiniSearch': '7.2.0', 'SiteSearchCore': 'unchanged',
                        'SiteSearchWireV3': 3, 'SiteSearchBinaryV7': 7},
        'worker': 'Unchanged separately loaded site-search-lzma-worker-v5.js and byte-v5.js; not bundled.',
    }
    return raw, manifest


def build_bundle_bytes(repo_root: Path = ROOT) -> bytes:
    """Pure expected bytes; never writes, installs or repairs a committed asset."""
    return _derive(Path(repo_root))[0]


def bundle_manifest(repo_root: Path = ROOT) -> dict:
    """Pure source/member SHA and exact segment binding for the same byte recipe."""
    return _derive(Path(repo_root))[1]


def validate_bundle(repo_root: Path = ROOT) -> list[str]:
    """Return strict read-only errors for absent, stale or altered generated files."""
    root = Path(repo_root)
    try:
        expected, manifest = _derive(root)
    except (OSError, ValueError, KeyError, TypeError) as error:
        return ['v7 search bundle member binding invalid: ' + str(error)]
    errors = []
    for relative, raw in ((OUTPUT, expected), (MANIFEST, _canonical(manifest))):
        path = root / relative
        if not path.is_file() or path.is_symlink() or path.read_bytes() != raw:
            errors.append('v7 search bundle missing or changed: ' + relative)
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--write', action='store_true', help='Explicit local generation after the pinned member printer')
    mode.add_argument('--check', action='store_true', help='Read-only check (also the default)')
    parser.add_argument('--repo-root', type=Path, default=ROOT)
    args = parser.parse_args()
    if args.write:
        if os.environ.get('CI', '').lower() in {'1', 'true'} or os.environ.get('GITHUB_ACTIONS') == 'true':
            parser.error('Runtime regeneration is not allowed in CI')
        raw, manifest = _derive(args.repo_root)
        (args.repo_root / OUTPUT).write_bytes(raw)
        (args.repo_root / MANIFEST).write_bytes(_canonical(manifest))
    errors = validate_bundle(args.repo_root)
    print(json.dumps({'status': 'FAIL' if errors else 'PASS', 'errors': errors}, separators=(',', ':')))
    return bool(errors)


if __name__ == '__main__':
    raise SystemExit(main())
