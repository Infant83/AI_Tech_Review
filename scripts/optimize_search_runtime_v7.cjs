/* Explicit offline maintenance: source-bound active7 local names, not a publisher. */
"use strict";
const fs = require('node:fs'), path = require('node:path'), os = require('node:os');
const crypto = require('node:crypto'), cp = require('node:child_process');
const sha = raw => crypto.createHash('sha256').update(raw).digest('hex');
const fail = message => { throw Error(message); };
const TOOL = {
  name: 'Terser', version: '5.44.1',
  package_sha256: 'bf0935740aa56dfa2b113671f2fbf2162f517630b1b493d8940435d732a7c2a5',
  bundle_sha256: '9a56763b35425aa5fbb9e66c75960b931089a3380a93507a5c7619ff55703989',
  tarball_integrity: 'sha512-t/R3R/n0MSwnnazuPpPNVO60LX0SKL45pyl9YlvxIdkH0Of7D5qM2EVe+yASRIlY5pZ73nclYJfNANGWPwFDZw=='
};
const PARSER = {
  name: 'Acorn', version: '8.19.0',
  package_sha256: '04d6fecaafb5e3d20a38fc3b64fed84bb3830a7759a8c00400ebcb87331fec00',
  bundle_sha256: 'b95392d79457d0357555c5ed3e56302d074b92dff119bcf3b44179500b10e9df'
};
const OPTIONS = {compress: false, mangle: {toplevel: false, properties: false},
  keep_fnames: true, keep_classnames: true, comments: '@license|@preserve'};
const SUPPORTED = new Set(('Program ExpressionStatement EmptyStatement Identifier PrivateIdentifier Literal ' +
  'FunctionDeclaration FunctionExpression ArrowFunctionExpression BlockStatement ReturnStatement ' +
  'VariableDeclaration VariableDeclarator ArrayExpression ObjectExpression Property SpreadElement RestElement ' +
  'ArrayPattern ObjectPattern AssignmentPattern CallExpression NewExpression MemberExpression ChainExpression ' +
  'ThisExpression Super BinaryExpression LogicalExpression ConditionalExpression AssignmentExpression ' +
  'UpdateExpression UnaryExpression SequenceExpression AwaitExpression YieldExpression ThrowStatement ' +
  'TryStatement CatchClause IfStatement ForStatement ForInStatement ForOfStatement WhileStatement DoWhileStatement ' +
  'SwitchStatement SwitchCase BreakStatement ContinueStatement LabeledStatement DebuggerStatement ' +
  'ClassDeclaration ClassExpression ClassBody MethodDefinition PropertyDefinition ' +
  'TemplateLiteral TemplateElement TaggedTemplateExpression MetaProperty ImportExpression').split(' '));

function normalizedBindings(acorn, code) {
  const comments = [];
  const ast = acorn.parse(code, {ecmaVersion: 2022, sourceType: 'script', onComment: comments});
  const scopes = new Map(), declarations = new Map(), labelsFor = new Map();
  let scopeCount = 0, bindingCount = 0, labelCount = 0;
  const makeScope = (kind, parent) => ({kind, parent, id: scopeCount++, bindings: new Map()});
  const define = (node, scope) => {
    if (!scope.bindings.has(node.name)) scope.bindings.set(node.name, 'b' + bindingCount++);
    declarations.set(node, scope.bindings.get(node.name)); scopes.set(node, scope);
  };
  const variableScope = scope => scope.kind === 'function' || scope.kind === 'program' ? scope : variableScope(scope.parent);
  function pattern(node, target, scope, labels) {
    if (!node) return;
    scopes.set(node, scope);
    if (node.type === 'Identifier') return define(node, target);
    if (node.type === 'RestElement') return pattern(node.argument, target, scope, labels);
    if (node.type === 'AssignmentPattern') { pattern(node.left, target, scope, labels); visit(node.right, scope, labels); return; }
    if (node.type === 'ArrayPattern') { for (const part of node.elements) pattern(part, target, scope, labels); return; }
    if (node.type === 'ObjectPattern') {
      for (const part of node.properties) {
        scopes.set(part, scope);
        if (part.type === 'RestElement') pattern(part.argument, target, scope, labels);
        else { visit(part.key, scope, labels); pattern(part.value, target, scope, labels); }
      }
      return;
    }
    fail('Unsupported declaration pattern: ' + node.type);
  }
  function visit(node, scope, labels = new Map()) {
    if (!node) return;
    if (!SUPPORTED.has(node.type)) fail('Unsupported structure: ' + node.type);
    scopes.set(node, scope);
    if (node.type === 'Program') { const s = makeScope('program', null); scopes.set(node, s); for (const n of node.body) visit(n, s, labels); return; }
    if (node.type === 'VariableDeclaration') {
      for (const item of node.declarations) {
        scopes.set(item, scope);
        pattern(item.id, node.kind === 'var' ? variableScope(scope) : scope, scope, labels);
        visit(item.init, scope, labels);
      }
      return;
    }
    if (['FunctionDeclaration', 'FunctionExpression', 'ArrowFunctionExpression'].includes(node.type)) {
      let parent = scope;
      if (node.type === 'FunctionDeclaration' && node.id) define(node.id, scope);
      if (node.type === 'FunctionExpression' && node.id) { parent = makeScope('function-name', scope); define(node.id, parent); }
      const s = makeScope('function', parent);
      for (const parameter of node.params) pattern(parameter, s, s, new Map());
      visit(node.body, s, new Map()); return;
    }
    if (['ClassDeclaration', 'ClassExpression'].includes(node.type)) {
      if (node.type === 'ClassDeclaration' && node.id) define(node.id, scope);
      const s = makeScope('class', scope);
      if (node.id) define(node.id, s);
      visit(node.superClass, scope, labels); visit(node.body, s, labels); return;
    }
    if (node.type === 'BlockStatement') { const s = makeScope('block', scope); scopes.set(node, s); for (const n of node.body) visit(n, s, labels); return; }
    if (node.type === 'CatchClause') { const s = makeScope('catch', scope); scopes.set(node, s); pattern(node.param, s, s, labels); visit(node.body, s, labels); return; }
    if (['ForStatement', 'ForInStatement', 'ForOfStatement'].includes(node.type)) {
      const s = makeScope('loop', scope); scopes.set(node, s);
      for (const key of ['init', 'left', 'right', 'test', 'update', 'body']) visit(node[key], s, labels);
      return;
    }
    if (node.type === 'SwitchStatement') { visit(node.discriminant, scope, labels); const s = makeScope('switch', scope); for (const n of node.cases) visit(n, s, labels); return; }
    if (node.type === 'LabeledStatement') {
      const next = new Map(labels), id = 'l' + labelCount++; next.set(node.label.name, id); labelsFor.set(node.label, id);
      visit(node.body, scope, next); return;
    }
    if (node.type === 'BreakStatement' || node.type === 'ContinueStatement') {
      if (node.label) { const id = labels.get(node.label.name); if (!id) fail('Unknown label binding'); labelsFor.set(node.label, id); }
      return;
    }
    for (const [key, value] of Object.entries(node)) {
      if (['start', 'end', 'loc', 'range'].includes(key)) continue;
      if (Array.isArray(value)) for (const child of value) { if (child && typeof child.type === 'string') visit(child, scope, labels); }
      else if (value && typeof value.type === 'string') visit(value, scope, labels);
    }
  }
  visit(ast, null);
  function identifier(node, publicName) {
    if (publicName || node.type === 'PrivateIdentifier') return {type: node.type, name: node.name};
    if (labelsFor.has(node)) return {type: 'Identifier', binding: labelsFor.get(node)};
    if (declarations.has(node)) return {type: 'Identifier', binding: declarations.get(node)};
    let scope = scopes.get(node);
    while (scope) {
      if (scope.bindings.has(node.name)) return {type: 'Identifier', binding: scope.bindings.get(node.name)};
      scope = scope.parent;
    }
    return {type: 'Identifier', global: node.name};
  }
  function canonical(value, publicName = false) {
    if (value === null || typeof value !== 'object') return typeof value === 'bigint' ? {bigint: String(value)} : value;
    if (Array.isArray(value)) return value.map(item => canonical(item));
    if (value.type === 'Identifier' || value.type === 'PrivateIdentifier') return identifier(value, publicName);
    if (value.type && !SUPPORTED.has(value.type)) fail('Unsupported canonical structure: ' + value.type);
    const out = {};
    for (const key of Object.keys(value).sort()) {
      if (['start', 'end', 'loc', 'range'].includes(key)) continue;
      if (value.type === 'Literal' && ['raw', 'bigint'].includes(key)) continue;
      if (value.type === 'Literal' && value.regex && key === 'value') continue;
      if (value.type === 'Property' && key === 'shorthand') { out.shorthand = false; continue; }
      if ((value.type === 'Program' || value.type === 'BlockStatement') && key === 'body') {
        out.body = value.body.filter(item => item.type !== 'EmptyStatement').map(item => canonical(item)); continue;
      }
      const property = key === 'key' && ['Property', 'MethodDefinition', 'PropertyDefinition'].includes(value.type) && !value.computed;
      const member = key === 'property' && (value.type === 'MemberExpression' && !value.computed || value.type === 'MetaProperty');
      const meta = key === 'meta' && value.type === 'MetaProperty';
      out[key] = canonical(value[key], property || member || meta);
    }
    if (['FunctionDeclaration', 'FunctionExpression', 'ClassDeclaration', 'ClassExpression'].includes(value.type)) out.preserved_name = value.id?.name || null;
    return out;
  }
  return {canonical: canonical(ast), bindingCount, scopeCount,
    licenses: comments.filter(c => /@license|@preserve/.test(c.value)).map(c => c.value)};
}

async function main() {
  if (/^(1|true)$/i.test(process.env.CI || '') || process.env.GITHUB_ACTIONS === 'true') fail('Runtime optimization is not allowed in CI');
  const args = process.argv.slice(2), options = {};
  for (let i = 0; i < args.length; i++) {
    if (args[i] === '--write') options.write = true;
    else if (['--node-modules', '--python', '--repo-root'].includes(args[i]) && args[i + 1]) options[args[i].slice(2)] = args[++i];
    else fail('Expected --write --node-modules <existing pinned modules> [--python <python3>] [--repo-root <root>]');
  }
  if (!options.write || !options['node-modules']) fail('Explicit local --write and pinned dependencies are required');
  const root = path.resolve(options['repo-root'] || path.join(__dirname, '..'));
  const deps = path.resolve(options['node-modules']), python = options.python || 'python3';
  for (const [folder, profile] of [['terser', TOOL], ['acorn', PARSER]]) {
    const pkg = fs.readFileSync(path.join(deps, folder, 'package.json'));
    if (JSON.parse(pkg).version !== profile.version || sha(pkg) !== profile.package_sha256) fail('Pinned optimizer/parser package changed');
    const member = path.join(deps, folder, 'dist', folder === 'terser' ? 'bundle.min.js' : 'acorn.js');
    if (sha(fs.readFileSync(member)) !== profile.bundle_sha256) fail('Pinned optimizer/parser bytes changed');
  }
  const lock = JSON.parse(fs.readFileSync(path.join(deps, '.package-lock.json'))).packages['node_modules/terser'];
  if (lock.version !== TOOL.version || lock.integrity !== TOOL.tarball_integrity) fail('Pinned optimizer integrity changed');
  const terser = require(path.join(deps, 'terser/dist/bundle.min.js'));
  const acorn = require(path.join(deps, 'acorn/dist/acorn.js'));
  const source = cp.execFileSync(python, ['-c', 'import sys; from scripts.build_search_runtime_v7 import source_bundle_bytes; sys.stdout.buffer.write(source_bundle_bytes())'], {cwd: root, maxBuffer: 1024 * 1024, timeout: 15000});
  const result = await terser.minify(source.toString('utf8'), {compress: false, mangle: {toplevel: false, properties: false},
    keep_fnames: true, keep_classnames: true, format: {comments: /@license|@preserve/}});
  if (typeof result.code !== 'string' || !result.code) fail('No finite optimized output');
  const output = Buffer.from('/* ATRL search v7 */\n' + result.code + '\n;\n');
  const before = normalizedBindings(acorn, source.toString('utf8'));
  const after = normalizedBindings(acorn, output.toString('utf8'));
  const inputAST = JSON.stringify(before.canonical), outputAST = JSON.stringify(after.canonical);
  if (inputAST !== outputAST || JSON.stringify(before.licenses) !== JSON.stringify(after.licenses)
      || before.bindingCount !== after.bindingCount || before.scopeCount !== after.scopeCount) fail('Local binding, public name, literal or control-flow structure changed');
  const temp = fs.mkdtempSync(path.join(os.tmpdir(), 'atrl-runtime7-'));
  const inputFile = path.join(temp, 'input.js'), outputFile = path.join(temp, 'output.js');
  fs.writeFileSync(inputFile, source); fs.writeFileSync(outputFile, output);
  const structure = {profile: 'acorn-lexical-bindings-v1', input_ast_sha256: sha(inputAST), output_ast_sha256: sha(outputAST),
    binding_count: before.bindingCount, scope_count: before.scopeCount, public_names_and_literal_values_preserved: true};
  const meta = {version: 1, format: 'atrl-search-runtime-v7-source-edits',
    generator: {path: 'scripts/optimize_search_runtime_v7.cjs', sha256: sha(fs.readFileSync(__filename))},
    tool: TOOL, parser: PARSER, options: OPTIONS, structure};
  const code = 'import json,sys; from pathlib import Path; from scripts.build_search_runtime_v7 import _source_derive,_canonical,_sha,make_edits,OPTIMIZER,OUTPUT; ' +
    'm=json.loads(sys.stdin.read()); source,sm=_source_derive(Path.cwd()); actual=Path(sys.argv[1]).read_bytes(); output=Path(sys.argv[2]).read_bytes(); ' +
    'assert source==actual; m["input"]={"bytes":len(source),"sha256":_sha(source),"source_manifest_sha256":_sha(_canonical(sm))}; ' +
    'm["output"]={"path":OUTPUT,"bytes":len(output),"sha256":_sha(output)}; m["edits"]=make_edits(source,output); ' +
    'Path(OPTIMIZER).write_bytes(_canonical(m)); print(json.dumps({"input_bytes":len(source),"output_bytes":len(output),"output_sha256":_sha(output),"edits":len(m["edits"])}))';
  const recipe = JSON.parse(cp.execFileSync(python, ['-c', code, inputFile, outputFile], {cwd: root, input: JSON.stringify(meta), timeout: 30000, maxBuffer: 1024 * 1024}));
  const check = cp.execFileSync(python, ['scripts/build_search_runtime_v7.py', '--write'], {cwd: root, timeout: 15000, maxBuffer: 1024 * 1024}).toString().trim();
  fs.rmSync(temp, {recursive: true});
  process.stdout.write(JSON.stringify({status: 'GENERATED_SOURCE_BOUND_ACTIVE7_LOCAL_NAMES', ...recipe, structure, validation: JSON.parse(check)}) + '\n');
}
module.exports = {normalizedBindings};
if (require.main === module) main().catch(error => { process.stderr.write(error.stack + '\n'); process.exitCode = 1; });
