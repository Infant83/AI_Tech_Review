"use strict";
// Offline lifetime accounting. Executes only repository scripts, never snapshot JS.
const fs = require("node:fs"), path = require("node:path"), vm = require("node:vm");
const assert = require("node:assert/strict");
const {createHash, webcrypto} = require("node:crypto");
const sourceDir = path.join(__dirname, "public_assets");
const source = name => fs.readFileSync(path.join(sourceDir, name), "utf8");
const sha = raw => createHash("sha256").update(raw).digest("hex");
const root = new URL("https://fixture.invalid/AI_Tech_Review/");
const plain = value => JSON.parse(JSON.stringify(value));
const deferred = () => { let resolve; const promise = new Promise(r => { resolve = r; }); return {promise, resolve}; };

function reduce(events) {
  const totals = {requests: 0, bodyCompletions: 0, streamErrors: 0, aborts: 0, readerCancels: 0,
    bodyBytes: 0, firstCompleteBodyBytes: 0, repeatCompleteBodyBytes: 0, retryAfterStreamErrorCompleteBytes: 0,
    failedStreamPartialBytes: 0, staleOnlyCompleteBodyBytes: 0, sharedWithCurrentCompleteBodyBytes: 0,
    maxInflight: 0, maxSchedulerWaiting: 0};
  const attempts = new Map(), succeeded = new Set(), failed = new Set();
  let active = 0;
  for (const e of events) {
    if (e.type === "start") {
      totals.requests++; totals.maxInflight = Math.max(totals.maxInflight, ++active);
      attempts.set(e.attempt, {key:e.key, bytes:0});
    } else if (e.type === "chunk") {
      attempts.get(e.attempt).bytes += e.bytes; totals.bodyBytes += e.bytes;
    } else if (e.type === "complete" || e.type === "error") {
      const a = attempts.get(e.attempt); assert.ok(a && !a.done); a.done = true; active--;
      if (e.type === "error") {
        totals.streamErrors++; totals.failedStreamPartialBytes += a.bytes; failed.add(a.key);
      } else {
        totals.bodyCompletions++;
        if (succeeded.has(a.key)) totals.repeatCompleteBodyBytes += a.bytes;
        else { totals.firstCompleteBodyBytes += a.bytes; succeeded.add(a.key); }
        if (failed.has(a.key)) { totals.retryAfterStreamErrorCompleteBytes += a.bytes; failed.delete(a.key); }
        if (e.completionClass === "stale-only") totals.staleOnlyCompleteBodyBytes += a.bytes;
        if (e.completionClass === "shared-current") totals.sharedWithCurrentCompleteBodyBytes += a.bytes;
      }
    } else if (e.type === "abort") totals.aborts++;
    else if (e.type === "reader-cancel") totals.readerCancels++;
    else if (e.type === "scheduler") totals.maxSchedulerWaiting = Math.max(totals.maxSchedulerWaiting, e.waiting);
  }
  assert.equal(active, 0, "unfinished fetch ledger");
  assert.equal(totals.bodyBytes, totals.firstCompleteBodyBytes + totals.repeatCompleteBodyBytes + totals.failedStreamPartialBytes);
  return totals;
}

function instrument(text) {
  const need = "return function get(hash) {\n      check(digest(hash));";
  const dispatch = "if (active < 4 && waiting.length) { active++; waiting.shift()(); }";
  assert.equal(text.split(need).length, 2, "get hook anchor changed");
  assert.equal(text.split(dispatch).length, 2, "scheduler hook anchor changed");
  return text.replace(need, need + "\n      host.__need(hash, objects.has(hash), pending.has(hash));")
    .replace(dispatch, dispatch + "\n      host.__scheduler(active, waiting.length);");
}

function harness(files, {instrumented = true, failOnce} = {}) {
  const events = [], needs = new Map(), starts = [], ids = [];
  let gate = deferred(), held = false, owner = null, current = null, number = 0, failed = false;
  function note(type, data = {}) { events.push({seq:events.length, type, ...data}); }
  function need(hash, cached, pending) {
    if (cached) return;
    if (!pending) needs.set(hash + ".json", new Set());
    if (owner !== null) needs.get(hash + ".json").add(owner);
  }
  async function fetch(url, options = {}) {
    assert.equal(url.origin, root.origin); assert.equal(options.credentials, "omit");
    assert.equal(options.mode, "same-origin"); assert.equal(options.redirect, "error");
    assert.equal(options.referrerPolicy, "no-referrer");
    const key = url.pathname.split("/").at(-1);
    assert.match(key, /^(catalog|[a-f0-9]{64})\.json$/);
    assert.equal(url.pathname, root.pathname + "assets/search-index/" + key);
    if (key !== "catalog.json") assert.equal(url.search, "");
    assert.ok(Object.hasOwn(files, key), "snapshot lacks requested part: " + key);
    const raw = Buffer.from(files[key]), attempt = ++number, consumers = needs.get(key) || new Set();
    const wait = held ? gate.promise : Promise.resolve();
    const injectFailure = key === failOnce && !failed; if (injectFailure) failed = true;
    note("start", {attempt, key}); starts.push(key);
    for (const waiter of ids) if (starts.length >= waiter.count) waiter.resolve();
    let part = 0, ended = false;
    const abort = () => note("abort", {attempt});
    options.signal?.addEventListener("abort", abort, {once:true});
    const finish = type => {
      if (ended) return; ended = true; options.signal?.removeEventListener("abort", abort);
      const active = current !== null && consumers.has(current);
      const stale = [...consumers].some(x => x !== current);
      note(type, {attempt, completionClass: active && stale ? "shared-current" : !active && stale ? "stale-only" : "current-or-unowned"});
    };
    const body = new ReadableStream({
      async pull(controller) {
        await wait;
        if (options.signal?.aborted || (injectFailure && part === 1)) {
          controller.error(Error("fixture interrupted stream")); return;
        }
        if (part < 2) {
          const cut = Math.ceil(raw.length / 2), chunk = part++ === 0 ? raw.subarray(0, cut) : raw.subarray(cut);
          controller.enqueue(chunk);
        } else controller.close();
      }
    });
    return {ok:true, body:{getReader() {
      const reader = body.getReader();
      return {
        async read() {
          try {
            const result = await reader.read();
            if (result.done) finish("complete");
            else note("chunk", {attempt, bytes:result.value.byteLength});
            return result;
          } catch (error) { finish("error"); throw error; }
        },
        async cancel() { note("reader-cancel", {attempt}); finish("error"); return reader.cancel(); },
        releaseLock() { reader.releaseLock(); }
      };
    }}};
  }
  const context = vm.createContext({location:root, crypto:webcrypto, URL, TextDecoder, TextEncoder,
    setTimeout, clearTimeout, AbortController, Uint8Array, DataView, ArrayBuffer, fetch,
    __need:need, __scheduler:(active, waiting) => note("scheduler", {active, waiting})});
  vm.runInContext(source("site-search-runtime-v7-local.js"), context, {timeout:2000});
  const original = source("site-search-index.js");
  vm.runInContext(instrumented ? instrument(original) : original, context, {timeout:2000});
  return {
    events, starts, context, sourceSHA:sha(original), instrumentedSHA:instrumented ? sha(instrument(original)) : null,
    current(value) { current = value; },
    call(who, action) { owner = who; try { return action(); } finally { owner = null; } },
    hold() { held = true; gate = deferred(); },
    release() { held = false; gate.resolve(); },
    started(count) {
      if (starts.length >= count) return Promise.resolve();
      return new Promise((resolve, reject) => {
        const timer = setTimeout(() => reject(Error("fixture start barrier timed out")), 2000);
        ids.push({count, resolve:() => { clearTimeout(timer); resolve(); }});
      });
    },
    open() { return context.SiteSearchIndex.open(root, sha(files["catalog.json"])); }
  };
}

async function query(h, engine, who, query, scope) {
  const hits = await h.call(who, () => engine.search(query, scope));
  const page = await h.call(who, () => engine.page(hits, 0, 10));
  return plain(page.map(row => row.id));
}

async function scenario(files, workload, kind, instrumented = true) {
  const h = harness(files, {instrumented}); const engine = await h.open();
  const date = workload.at(-1), first = workload[0], second = workload[1]; let rows;
  if (kind === "warm-repeat") {
    h.current("A"); rows = [await query(h, engine, "A", ...date)];
    const before = h.starts.length; rows.push(await query(h, engine, "A", ...date));
    assert.equal(h.starts.length, before);
  } else if (kind === "pending-share") {
    h.hold(); h.current("B"); const before = h.starts.length;
    const a = query(h, engine, "A", ...date), b = query(h, engine, "B", ...date);
    await h.started(before + 4); h.release(); rows = await Promise.all([a, b]);
    assert.equal(h.starts.length - before, rows[0].length);
  } else if (kind === "long-sequential") {
    rows = []; let n = 0;
    for (const args of workload) { const who = "q" + n++; h.current(who); rows.push(await query(h, engine, who, ...args)); }
  } else if (kind === "superseded-overlap") {
    h.hold(); h.current("old"); const before = h.starts.length;
    const old = query(h, engine, "old", ...first); await h.started(before + 4);
    h.current("new"); const newer = query(h, engine, "new", ...second);
    h.release(); rows = await Promise.all([old, newer]);
  } else throw Error("Unknown meter scenario");
  return {scenario:kind, source_sha256:h.sourceSHA, instrumented_sha256:h.instrumentedSHA,
    metrics:reduce(h.events), request_keys:h.starts, result_IDs:rows, events:h.events};
}

function validateInput(input) {
  assert.match(input.binding.revision, /^[a-f0-9]{40}$/);
  assert.match(input.binding.catalog_sha256, /^[a-f0-9]{64}$/);
  assert.ok(Object.keys(input.files).length <= 512);
  let total = 0; const files = {};
  for (const [key, text] of Object.entries(input.files)) {
    assert.equal(typeof text, "string"); const bytes = Buffer.byteLength(text); total += bytes;
    assert.ok(bytes <= 2 * 1024 * 1024 && total <= 8 * 1024 * 1024);
    if (key.startsWith("assets/search-index/")) {
      const name = key.slice("assets/search-index/".length); assert.match(name, /^(catalog|[a-f0-9]{64})\.json$/);
      assert.equal(sha(text), name === "catalog.json" ? input.binding.catalog_sha256 : name.slice(0,64));
      files[name] = text;
    } else {
      const name = key.slice("assets/".length);
      assert.ok(["site-search-index.js", "site-search-runtime-v7-local.js"].includes(name));
      assert.equal(key, "assets/" + name);
      assert.equal(sha(text), sha(source(name))); assert.equal(sha(text), input.binding.scripts[name]);
    }
  }
  assert.ok(files["catalog.json"]);
  for (const name of ["site-search-index.js", "site-search-runtime-v7-local.js"]) {
    assert.ok(Object.hasOwn(input.files, "assets/" + name), "missing source script");
    assert.equal(input.binding.scripts[name], sha(source(name)));
  }
  assert.equal(input.workload.length, 3);
  input.workload.forEach(([q,s]) => { assert.equal(typeof q,"string"); assert.ok(q.length <= 180); assert.ok(["all","briefings"].includes(s)); });
  return files;
}

async function audit(input) {
  const files = validateInput(input), reports = [];
  for (const name of ["warm-repeat", "pending-share", "long-sequential", "superseded-overlap"]) {
    const measured = await scenario(files, input.workload, name);
    const replay = await scenario(files, input.workload, name, false);
    assert.deepEqual(measured.request_keys, replay.request_keys, "hook changed request trace");
    assert.deepEqual(measured.result_IDs, replay.result_IDs, "hook changed returned IDs");
    assert.equal(measured.metrics.bodyBytes, replay.metrics.bodyBytes);
    assert.ok(measured.metrics.maxInflight <= 4);
    measured.unmodified_replay_same_requests_bytes_IDs = true; reports.push(measured);
  }
  return {version:1, binding:input.binding, workload:input.workload, reports,
    units:"Uncompressed body bytes returned by the offline fixture reader. First/repeat are request-key body EOF, not SHA/JSON verification or cache admission. Stream errors are separate from later search rejection. Not gzip/wire/TLS/billing/CPU/latency.",
    scope:"Index engine only. Test-only source-hash-bound hooks observe private waiting[] after dispatch. Current/stale owners are harness labels, not UI generations. Completion-time stale-only bytes may benefit later cache reuse; shared bytes are not called wasted. No controller, provider, full ranking oracle or all-race acceptance."};
}
module.exports = {reduce, instrument, harness, query, scenario, validateInput, audit, root};
if (require.main === module) {
  const file = process.argv[2]; assert.ok(file && fs.statSync(file).size <= 16 * 1024 * 1024);
  audit(JSON.parse(fs.readFileSync(file,"utf8"))).then(report => process.stdout.write(JSON.stringify(report,null,2)+"\n"))
    .catch(error => { process.stderr.write(error.stack+"\n"); process.exitCode=1; });
}
