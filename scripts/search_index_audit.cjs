"use strict";
// No network and no execution of scripts from an untrusted output directory.
// Compare real request lists and exact ranking with a complete local oracle.
const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
const {createHash} = require("node:crypto");
const index = require("./public_assets/site-search-index.js");
const core = require("./public_assets/site-search-core.js");
const MiniSearch = require("./public_assets/minisearch.js");
const directory = process.argv[2];
const file = name => {
  assert.match(name, /^(?:catalog|[a-f0-9]{64})\.json$/);
  return fs.readFileSync(path.join(directory, name));
};
const catalog = file("catalog.json");
const sha = createHash("sha256").update(catalog).digest("hex");
const rows = JSON.parse(catalog).rows.map(row => JSON.parse(file(row[3] + ".json")));
const oracle = core.create(MiniSearch, rows);
const root = new URL("https://example.invalid/");
globalThis.location = root;
const requests = [];
globalThis.fetch = async url => {
  assert.equal(url.origin, root.origin);
  const name = path.basename(url.pathname);
  requests.push(name);
  return new Response(file(name));
};
(async () => {
  const report = [];
  for (const [query, scope] of [
    ["DQE", "lectures"], ["Qmod", "all"], ["양자", "all"], ["quantum", "all"],
    ["양자 오류", "all"], ["error correction", "all"], ["wind", "lectures"],
    ["2026-12", "briefings"], ["", "reviews"], ["", "books"]
  ]) {
    requests.length = 0;
    const engine = await index.open(root, sha);
    const matches = await engine.search(query, scope);
    const expected = oracle.search(query, scope);
    const ranks = data => data.map(row => [row.id, row.score]);
    assert.deepEqual(ranks(matches), ranks(expected));
    const first = await engine.page(matches, 0, 10);
    assert.deepEqual(first, expected.slice(0, 10));
    const cold = requests.splice(0);
    assert.deepEqual(await engine.page(matches, 10, 10), expected.slice(10, 20));
    report.push({query, scope, hits: matches.length, cold, next: requests.splice(0)});
  }
  process.stdout.write(JSON.stringify(report));
})().catch(error => {console.error(error); process.exitCode = 1;});
