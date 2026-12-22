"""Reproduce the active7 runtime from its four verified members and byte recipe.

The publisher imports read-only validation; it never regenerates runtime assets.
Only an explicit local --write creates the committed bundle and its manifest.
"""
from __future__ import annotations

import argparse
import base64
import binascii
import hashlib
import json
import os
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = 'scripts/public_assets/site-search-runtime-v7.js'
MANIFEST = 'scripts/search-runtime-bundle-v7.json'
PRINT_MANIFEST = 'scripts/print-only-listing-assets.json'
OPTIMIZER = 'scripts/search-runtime-optimizer-v7.json'
GENERATOR = 'scripts/optimize_search_runtime_v7.cjs'
MAX_SOURCE_BYTES = 256 * 1024
MAX_RECIPE_BYTES = 1024 * 1024
MAX_EDITS = 4096
TOOL = {
    'name': 'Terser', 'version': '5.44.1',
    'package_sha256': 'bf0935740aa56dfa2b113671f2fbf2162f517630b1b493d8940435d732a7c2a5',
    'bundle_sha256': '9a56763b35425aa5fbb9e66c75960b931089a3380a93507a5c7619ff55703989',
    'tarball_integrity': 'sha512-t/R3R/n0MSwnnazuPpPNVO60LX0SKL45pyl9YlvxIdkH0Of7D5qM2EVe+yASRIlY5pZ73nclYJfNANGWPwFDZw==',
}
PARSER = {
    'name': 'Acorn', 'version': '8.19.0',
    'package_sha256': '04d6fecaafb5e3d20a38fc3b64fed84bb3830a7759a8c00400ebcb87331fec00',
    'bundle_sha256': 'b95392d79457d0357555c5ed3e56302d074b92dff119bcf3b44179500b10e9df',
}
OPTIONS = {'compress': False, 'mangle': {'toplevel': False, 'properties': False},
           'keep_fnames': True, 'keep_classnames': True,
           'comments': '@license|@preserve'}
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
    if path.stat().st_size > MAX_RECIPE_BYTES:
        raise ValueError('Search bundle input exceeds its file limit: ' + relative)
    return path.read_bytes()


def _source_derive(repo_root: Path) -> tuple[bytes, dict]:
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
    if len(raw) > MAX_SOURCE_BYTES:
        raise ValueError('Search bundle source exceeds its limit')
    raw.decode('utf-8', errors='strict')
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


def source_bundle_bytes(repo_root: Path = ROOT) -> bytes:
    """Exact original member recipe, independent of the optimized output file."""
    return _source_derive(Path(repo_root))[0]


def _need(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _unique(pairs):
    value = {}
    for key, item in pairs:
        _need(key not in value, 'Duplicate optimizer key')
        value[key] = item
    return value


def _digest(value) -> bool:
    return type(value) is str and re.fullmatch(r'[a-f0-9]{64}', value) is not None


def _integer(value, maximum: int) -> bool:
    return type(value) is int and 0 <= value <= maximum


def _same(left, right) -> bool:
    """Keep fixed boolean/numeric profile values distinct, including nested ones."""
    if type(left) is not type(right):
        return False
    if type(right) is dict:
        return set(left) == set(right) and all(_same(left[key], value) for key, value in right.items())
    if type(right) is list:
        return len(left) == len(right) and all(_same(a, b) for a, b in zip(left, right))
    return left == right


def apply_edits(source: bytes, edits: list) -> bytes:
    """Apply bounded raw-byte edits; all unmodified source gaps are copied."""
    _need(type(source) is bytes and len(source) <= MAX_SOURCE_BYTES, 'Optimizer source limit')
    source.decode('utf-8', errors='strict')
    _need(type(edits) is list and 0 < len(edits) <= MAX_EDITS, 'Optimizer edit limit')
    cursor, previous, output = 0, -1, bytearray()
    for edit in edits:
        _need(type(edit) is dict and set(edit) == {'at', 'delete', 'old_sha256', 'insert'}, 'Optimizer edit keys')
        at, count = edit['at'], edit['delete']
        _need(_integer(at, len(source)) and _integer(count, len(source))
              and at > previous and at >= cursor and at + count <= len(source), 'Optimizer edit range')
        _need(_digest(edit['old_sha256']) and _sha(source[at:at + count]) == edit['old_sha256'], 'Optimizer original slice changed')
        encoded = edit['insert']
        _need(type(encoded) is str and len(encoded) <= 4 * ((MAX_SOURCE_BYTES + 2) // 3), 'Optimizer replacement limit')
        try:
            replacement = base64.b64decode(encoded, validate=True)
        except (ValueError, binascii.Error) as error:
            raise ValueError('Optimizer replacement base64') from error
        _need(base64.b64encode(replacement).decode('ascii') == encoded, 'Optimizer replacement canonical base64')
        _need(count or replacement, 'Optimizer empty edit')
        _need(replacement != source[at:at + count], 'Optimizer no-op edit')
        output.extend(source[cursor:at]); output.extend(replacement)
        _need(len(output) <= MAX_SOURCE_BYTES, 'Optimizer output limit')
        cursor, previous = at + count, at
    output.extend(source[cursor:])
    _need(0 < len(output) <= MAX_SOURCE_BYTES, 'Optimizer output limit')
    result = bytes(output)
    result.decode('utf-8', errors='strict')
    return result


def make_edits(source: bytes, output: bytes) -> list:
    """Maintenance-only recipe creation; publication never calls this helper."""
    import difflib
    _need(type(source) is bytes and type(output) is bytes
          and len(source) <= MAX_SOURCE_BYTES and len(output) <= MAX_SOURCE_BYTES, 'Optimizer generation limit')
    edits = []
    for kind, start, end, new_start, new_end in difflib.SequenceMatcher(None, source, output, autojunk=False).get_opcodes():
        if kind != 'equal':
            edits.append({'at': start, 'delete': end - start,
                          'old_sha256': _sha(source[start:end]),
                          'insert': base64.b64encode(output[new_start:new_end]).decode('ascii')})
    _need(apply_edits(source, edits) == output, 'Optimizer recipe inverse')
    return edits


def _derive(repo_root: Path) -> tuple[bytes, dict]:
    root = Path(repo_root)
    source, original = _source_derive(root)
    raw_recipe = _read(root, OPTIMIZER)
    _need(0 < len(raw_recipe) <= MAX_RECIPE_BYTES, 'Optimizer recipe file limit')
    recipe = json.loads(raw_recipe, object_pairs_hook=_unique,
                        parse_constant=lambda _: (_ for _ in ()).throw(ValueError('Nonfinite optimizer JSON')))
    _need(type(recipe) is dict and set(recipe) == {'version', 'format', 'generator', 'tool', 'parser',
          'options', 'input', 'output', 'structure', 'edits'}, 'Optimizer recipe keys')
    _need(type(recipe['version']) is int and recipe['version'] == 1
          and recipe['format'] == 'atrl-search-runtime-v7-source-edits', 'Optimizer recipe version')
    _need(raw_recipe == _canonical(recipe), 'Optimizer recipe canonical JSON')
    _need(_same(recipe['tool'], TOOL) and _same(recipe['parser'], PARSER)
          and _same(recipe['options'], OPTIONS), 'Optimizer tool profile changed')
    generator = recipe['generator']
    _need(type(generator) is dict and set(generator) == {'path', 'sha256'}
          and generator['path'] == GENERATOR and _digest(generator['sha256'])
          and _sha(_read(root, GENERATOR)) == generator['sha256'], 'Optimizer generator changed')
    expected_input = {'bytes': len(source), 'sha256': _sha(source),
                      'source_manifest_sha256': _sha(_canonical(original))}
    _need(_same(recipe['input'], expected_input), 'Optimizer original source binding changed')
    structure = recipe['structure']
    _need(type(structure) is dict and set(structure) == {'profile', 'input_ast_sha256', 'output_ast_sha256',
          'binding_count', 'scope_count', 'public_names_and_literal_values_preserved'}, 'Optimizer structure keys')
    _need(structure['profile'] == 'acorn-lexical-bindings-v1'
          and _digest(structure['input_ast_sha256'])
          and structure['input_ast_sha256'] == structure['output_ast_sha256']
          and _integer(structure['binding_count'], 100_000) and structure['binding_count'] > 0
          and _integer(structure['scope_count'], 100_000) and structure['scope_count'] > 0
          and structure['public_names_and_literal_values_preserved'] is True, 'Optimizer structural binding invalid')
    # Compute expected bytes from independent verified inputs and the recipe
    # BEFORE validate_bundle reads the committed output. No output self-check.
    output = apply_edits(source, recipe['edits'])
    _need(_same(recipe['output'], {'path': OUTPUT, 'bytes': len(output), 'sha256': _sha(output)}), 'Optimizer output binding changed')
    _need(output.startswith(HEADER) and output.endswith(FOOTER), 'Optimizer fixed wrapper changed')
    manifest = {
        **original, 'version': 2, 'format': 'atrl-search-runtime-v7-source-edits',
        'method': 'Exact verified four-member INPUT followed by bounded source-bound byte edits from the pinned offline local-name optimizer; no runtime eval or publication regeneration.',
        'sha256': _sha(output), 'bytes': len(output),
        'members_scope': 'Exact original INPUT offsets and bytes, not optimized output segments.',
        'input': expected_input,
        'optimizer': {'path': OPTIMIZER, 'sha256': _sha(raw_recipe),
                      'generator': generator, 'tool': TOOL, 'parser': PARSER,
                      'options': OPTIONS, 'structure': structure},
    }
    return output, manifest


def build_bundle_bytes(repo_root: Path = ROOT) -> bytes:
    """Pure expected bytes; never writes, installs or repairs a committed asset."""
    return _derive(Path(repo_root))[0]


def bundle_manifest(repo_root: Path = ROOT) -> dict:
    """Pure source/member INPUT and optimizer/output binding for the byte recipe."""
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
