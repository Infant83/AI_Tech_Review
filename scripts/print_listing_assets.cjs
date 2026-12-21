/* Reproduce listing, reader and search assets; the legacy tool name stays.
 * Never run during publication CI. Pass a verified node_modules directory
 * containing Terser 5.44.1 and Acorn 8.19.0. Each printed member stays separate; versioned runtime composition is a separate exact-segment step.
 * Readable companions remain the maintenance source. No compression or mangling.
 */
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const deps = path.resolve(process.argv[2] || 'node_modules');
const terser = require(path.join(deps, 'terser'));
const acorn = require(path.join(deps, 'acorn'));
const version = require(path.join(deps, 'terser/package.json')).version;
if (version !== '5.44.1') throw new Error('Expected pinned Terser 5.44.1');
const parserVersion = require(path.join(deps, 'acorn/package.json')).version;
if (parserVersion !== '8.19.0') throw new Error('Expected pinned Acorn 8.19.0');
const outputs = [
  'scripts/assets/briefings.js',
  'scripts/public_assets/listing-pages.js',
  '.automation/reader-engagement/frontend/reader-activity.js',
  '.automation/reader-engagement/frontend/reader-engagement.js',
  '.automation/reader-engagement/frontend/reader-updates.js',
  'scripts/public_assets/site-search-wire-v3.js',
  'scripts/public_assets/site-search-v3.js',
  'scripts/public_assets/site-search-gzip-v4.js',
  'scripts/public_assets/site-search-gzip-worker-v4.js',
  'scripts/public_assets/site-search-v4.js',
  'scripts/public_assets/site-search-core.js',
  'scripts/public_assets/site-search-v5.js',
  'scripts/public_assets/site-search-lzma-v5.js',
  'scripts/public_assets/site-search-lzma-worker-v5.js',
  'scripts/public_assets/site-search-lzma-byte-v5.js',
  'scripts/public_assets/site-search-v6.js',
  'scripts/public_assets/site-search-lzma-v6.js',
  'scripts/public_assets/site-search-v7.js',
  'scripts/public_assets/site-search-binary-v7.js'
];
const ternarySpacing = new Set(outputs.slice(2));
const arrowPolicy = 'Single ASCII space after Arrow tokens using tokenizer offsets; no string replacement.';
const ternaryPolicy = 'Single ASCII space after ternary Question tokens using tokenizer offsets; no string replacement.';
function canonical(node) {
  if (Array.isArray(node)) return node.map(canonical);
  if (!node || typeof node !== 'object') return node;
  const out = {};
  for (const [key, value] of Object.entries(node)) {
    if (['start', 'end', 'loc'].includes(key) || (key === 'raw' && node.type === 'Literal')) continue;
    out[key] = canonical(value);
  }
  if (node.type === 'Property' && node.shorthand) {
    if (node.computed || node.method || node.kind !== 'init' || node.key.type !== 'Identifier' ||
        node.value.type !== 'Identifier' || node.key.name !== node.value.name) {
      throw new Error('Unsupported shorthand normalization');
    }
    out.shorthand = false;
  }
  return out;
}
const digest = text => crypto.createHash('sha256').update(text).digest('hex');
async function main() {
  const files = [];
  for (const output of outputs) {
    const source = output.replace('.js', '.source.js');
    const original = fs.readFileSync(source, 'utf8');
    const printed = await terser.minify(original, {
      compress: false, mangle: false, format: { comments: /@license|@preserve/ }
    });
    let code = printed.code;
    // Preserve code-expression boundaries for the unchanged public-text scan.
    // '?' is a ternary token, distinct from optional chaining/nullish tokens.
    // Token offsets leave literals, regexes and template raw text untouched.
    // The two adopted listing outputs retain their Arrow-only byte recipe.
    const questionSpace = ternarySpacing.has(output);
    const boundaries = [...acorn.tokenizer(code, { ecmaVersion: 'latest' })]
      .filter(token => token.type.label === '=>' || (questionSpace && token.type.label === '?'))
      .map(token => token.end);
    for (const end of boundaries.reverse()) code = code.slice(0, end) + ' ' + code.slice(end);
    const before = canonical(acorn.parse(original, { ecmaVersion: 'latest' }));
    const after = canonical(acorn.parse(code, { ecmaVersion: 'latest' }));
    if (JSON.stringify(before) !== JSON.stringify(after)) throw new Error('Semantic AST differs: ' + output);
    fs.writeFileSync(output, code);
    files.push({ source, output, source_sha256: digest(original), output_sha256: digest(code),
      source_bytes: Buffer.byteLength(original), output_bytes: Buffer.byteLength(code), semantic_AST_equivalent: true,
      printer_postprocess: questionSpace ? [arrowPolicy, ternaryPolicy] : [arrowPolicy] });
  }
  fs.writeFileSync('scripts/print-only-listing-assets.json', JSON.stringify({
    version: 1, status: 'PRINTING_ONLY_SEMANTIC_AST_VERIFIED', tool: 'Terser', tool_version: version,
    compression: false, mangling: false, comments_preserved: '@license|@preserve',
    reproduce: 'node scripts/print_listing_assets.cjs <verified-node_modules-directory>',
    parser: 'Acorn ' + parserVersion,
    printer_postprocess: 'Per-file tokenizer-offset spacing policies listed in files[].printer_postprocess; no string replacement.',
    AST_normalization: ['Positions excluded', 'Literal.raw excluded; template raw retained',
      'Noncomputed init {name} normalized to {name:name} only for equal Identifier names and no method'],
    scope: 'Listing, reader and search only; legacy manifest name retained. Readable originals preserved. This printer retains separate files and script execution boundaries; no compression, mangling, identifier/value/branch changes or runtime dependencies. Separately generated v6/v7 exact-segment bundles are bound by scripts/search-runtime-bundle-v6.json and scripts/search-runtime-bundle-v7.json, not produced by this printer.',
    files
  }, null, 2) + '\n');
}
main().catch(error => { process.stderr.write(error.message + '\n'); process.exitCode = 1; });
