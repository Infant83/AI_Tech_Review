"use strict";
const {test} = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs"), vm = require("node:vm"), path = require("node:path");
const {createHash, webcrypto} = require("node:crypto");
const {execFileSync} = require("node:child_process");
const {gzipSync} = require("node:zlib");
const dir = path.resolve(__dirname, "../scripts/public_assets");
const source = name => fs.readFileSync(path.join(dir, name), "utf8");
const index = require(path.join(dir, "site-search-index.js"));
const core = require(path.join(dir, "site-search-core.js"));
const MiniSearch = require(path.join(dir, "minisearch.js"));
const root = new URL("https://example.test/AI_Tech_Review/");
const sha = raw => createHash("sha256").update(raw).digest("hex");
const gzip = raw => gzipSync(raw, {level: 9}).length;
const plain = obj => JSON.parse(JSON.stringify(obj));

function browser(files) {
  const calls = [];
  let inflight = 0, maximum = 0;
  const context = vm.createContext({
    location: root, crypto: webcrypto, URL, TextDecoder, TextEncoder, setTimeout, clearTimeout,
    AbortController, Uint8Array, DataView, ArrayBuffer,
    async fetch(url, options) {
      assert.equal(options.credentials, "omit");
      assert.equal(options.mode, "same-origin");
      assert.equal(options.referrerPolicy, "no-referrer");
      assert.equal(options.redirect, "error");
      assert.equal(url.origin, root.origin);
      assert.match(url.pathname, /^\/AI_Tech_Review\/assets\/search-index\/(?:catalog|[a-f0-9]{64})\.json$/);
      const name = url.pathname.split("/").pop();
      if (name !== "catalog.json") assert.equal(url.search, "");
      calls.push(name);
      maximum = Math.max(maximum, ++inflight);
      await new Promise(resolve => setImmediate(resolve));
      inflight--;
      return Object.hasOwn(files, name) ? new Response(files[name]) : new Response("", {status:404});
    }
  });
  vm.runInContext(source("site-search-index.js"), context);
  vm.runInContext(source("site-search-runtime-v7-local.js"), context);
  assert.deepEqual(calls, []);
  return {calls, maximum: () => maximum,
    open: (hash = sha(files["catalog.json"]), base = root) => context.SiteSearchIndex.open(base, hash)};
}

// The shipping, frozen Binary7 snapshot provides authentic multilingual text,
// repeated prefixes, all scopes and real field lengths. Decode without a network.
const raw = execFileSync("python3", ["-B", "-c", [
  "import lzma,sys",
  "b=sys.stdin.buffer.read()",
  "sys.stdout.buffer.write(lzma.decompress(b[10+int.from_bytes(b[6:10],'little'):]))"
].join("\n")], {input:fs.readFileSync(path.join(dir, "../../publication/search-compatibility/v7-fe9fef64.bin"))});
const fixture = require(path.join(dir, "site-search-wire-v3.js")).decodeAsync(
  JSON.parse(raw), {yieldTask: () => Promise.resolve()}
).then(({records}) => {
  assert.equal(records.length, 259);
  const files = index.build(records);
  return {records, files, catalog: JSON.parse(files["catalog.json"]), oracle: core.create(MiniSearch, records)};
});

test("deterministic CLI binds unchanged complete records and ordered posting ranges", async () => {
  const {records, files, catalog} = await fixture;
  const built = execFileSync(process.execPath, [path.join(dir, "site-search-index.js")], {
    input: JSON.stringify(records), maxBuffer: 4 * 1024 * 1024
  });
  assert.deepEqual(JSON.parse(built), files);
  assert.equal(catalog.version, 1);
  assert.equal(catalog.rows.length, records.length);
  assert.equal(catalog.rows.length + catalog.ranges.length + 1, Object.keys(files).length);
  for (const [name, raw] of Object.entries(files)) {
    if (name !== "catalog.json") assert.equal(name, sha(raw) + ".json");
  }
  catalog.rows.forEach(([id, date, scope, hash], i) => {
    assert.deepEqual(JSON.parse(files[hash + ".json"]), records[i]);
    assert.deepEqual([id, date, scope], [records[i].id, records[i].date, records[i].scope]);
  });
  catalog.ranges.forEach(([first,last,hash], i) => {
    const chunk = JSON.parse(files[hash + ".json"]);
    assert.equal(first, chunk[0][0]);
    assert.equal(last, chunk.at(-1)[0]);
    assert.ok(i === 0 || first > catalog.ranges[i-1][1]);
  });
  assert.throws(() => index.build([records[0], records[0]]));
  assert.throws(() => index.build([{...records[0], headings: null}]));
});

test("shipping browser runtime preserves every ordered ID and numeric score and hydrates exact pages", async () => {
  const {files, oracle} = await fixture;
  const h = browser(files);
  const engine = await h.open();
  assert.deepEqual(h.calls, ["catalog.json"]);
  for (const [query, scope] of [
    ["", "lectures"], ["2026-11"], ["2026-11-28", "reviews"], ["!!!", "books"],
    ["양자"], ["quantum"], ["QML"], ["QEC"], ["error correction"], ["양자 quantum"],
    ["양자 머신 러닝"], ["머신러닝 포스 필드"], ["MLFF"], ["모델"], ["설계"], ["AI", "briefings"],
    ["science", "reviews"], ["q", "books"], ["ＭＬＦＦ"], ["quantum quantum"],
    ["K"], ["🧠"], ["양자", "unknown"], ["quantum computing simulation machine learning error"],
    ["no_such_search_record"]
  ]) {
    const expected = oracle.search(query, scope);
    const hits = await engine.search(query, scope);
    assert.deepEqual(plain(hits), expected.map(({id,date,scope,score}) =>
      score === undefined ? {id,date,scope} : {id,date,scope,score}), query);
    for (const start of [0, 10]) {
      const rows = await engine.page(hits, start, 10);
      assert.deepEqual(plain(rows), expected.slice(start, start + 10), query);
    }
  }
  assert.ok(h.maximum() <= 4);
});

test("cold query fetches selected files only, caches reusable results and isolates overlapping queries", async () => {
  const {files, catalog, oracle} = await fixture;
  const h = browser(files);
  const engine = await h.open();
  const empty = await engine.search("2026-09");
  assert.equal(h.calls.length, 1);
  assert.ok(empty.length > 0);
  const hits = await engine.search("양자 quantum", "all");
  assert.ok(h.calls.length < catalog.ranges.length);
  const initial = h.calls.length;
  await Promise.all([engine.page(hits, 0, 10), engine.page(hits, 0, 10)]);
  assert.equal(h.calls.length, initial + 10);
  const cold = gzip(source("site-search-index.js")) + gzip(source("site-search-runtime-v7-local.js")) +
    h.calls.reduce((sum, name) => sum + gzip(files[name]), 0);
  assert.ok(cold < 100000, String(cold));
  assert.deepEqual(plain(await engine.search("양자 quantum")), plain(hits));
  assert.equal(h.calls.length, initial + 10);
  const queries = ["과학", "QML", "quantum", "machine learning", "양자 quantum"];
  await Promise.all(queries.map(async query => {
    const result = await engine.search(query);
    assert.deepEqual(plain(await engine.page(result, 0)), oracle.search(query).slice(0, 10));
  }));
  assert.ok(h.maximum() <= 4);
  await assert.rejects(engine.page(hits, 0, 11));
  await assert.rejects(engine.page(hits, -1, 10));
  const other = await h.open();
  await assert.rejects(other.page(hits, 0, 10));
});

test("stale catalog, oversized responses and modified or missing files fail closed and retry", async () => {
  const {files, catalog, oracle} = await fixture;
  const copy = {...files};
  const h = browser(copy);
  await assert.rejects(h.open("f".repeat(64)));
  await assert.rejects(h.open(undefined, new URL("https://elsewhere.test/")));
  assert.equal(h.calls.length, 1);
  copy["catalog.json"] = " ".repeat(2 * 1024 * 1024 + 1);
  await assert.rejects(h.open(), /too large/);
  copy["catalog.json"] = files["catalog.json"];
  const engine = await h.open();
  const posting = catalog.ranges.find(([a, b]) => a <= "quantum" && b >= "quantum")[2] + ".json";
  copy[posting] += " ";
  await assert.rejects(engine.search("quantum"));
  copy[posting] = files[posting];
  const hits = await engine.search("quantum");
  const first = catalog.rows.find(([id]) => id === hits[0].id)[3] + ".json";
  delete copy[first];
  await assert.rejects(engine.page(hits, 0));
  copy[first] = files[first] + "\n";
  await assert.rejects(engine.page(hits, 0));
  copy[first] = files[first];
  const page = await engine.page(hits, 0);
  assert.deepEqual(plain(page), oracle.search("quantum").slice(0, 10));
  page[0].title = "Changed by a renderer";
  assert.deepEqual(plain(await engine.page(hits, 0)), oracle.search("quantum").slice(0, 10));
});

test("prefix matches crossing many chunks preserve insertion order, ties and repeated-term scores", async () => {
  const records = Array.from({length: 32}, (_, i) => {
    const title = "두글자" + i + " abc" + i;
    // Build the radix tree in a nonlexical order with overlaps between rows.
    const words = Array.from({length: 50}, (_, j) => (i * 37 + j * 101) % 521);
    const text = words.map(n => "abc" + n + " 두글" + n).join(" ");
    return {id: "id" + i, scope: "reviews", title, title_en: "", url: "url" + i, url_en: "",
      date: "2026-12-29", titles: title, topics: "abc", summary: "", summary_en: "", text, headings: title};
  });
  const files = index.build(records);
  assert.ok(JSON.parse(files["catalog.json"]).ranges.length > 6);
  const engine = await browser(files).open(), oracle = core.create(MiniSearch, records);
  for (const q of ["abc", "두글", "두글 abc", "abc abc1 abc", "abc 두글 ".repeat(30), "ab"]) {
    const result = await engine.search(q);
    const expected = oracle.search(q);
    assert.deepEqual(plain(result.map(r => [r.id,r.score])), expected.map(r => [r.id,r.score]));
    assert.deepEqual(plain(await engine.page(result, 20, 10)), expected.slice(20,30));
  }
});
