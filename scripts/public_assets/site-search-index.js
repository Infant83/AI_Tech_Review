/* Search the current catalog with the same MiniSearch and SiteSearchCore as v7.
 * Only the build step sees all rows. The browser fetches immutable postings and
 * hydrates at most one result page per request. No query is sent to the server.
 */
(function (host) {
  "use strict";
  const node = typeof module === "object" && !!module.exports;
  const fields = ["id", "scope", "title", "title_en", "url", "url_en", "date",
    "titles", "topics", "summary", "summary_en", "text", "headings"];
  const limit = 2 * 1024 * 1024;
  const digest = value => typeof value === "string" && /^[a-f0-9]{64}$/.test(value);
  const check = value => { if (!value) throw Error("Invalid search index"); };
  const validRow = row => row && Object.keys(row).length === fields.length &&
    fields.every(key => Object.hasOwn(row, key) && typeof row[key] === "string");
  const dependencies = () => node
    ? [require("./minisearch.js"), require("./site-search-core.js")]
    : [host.MiniSearch, host.SiteSearchCore];

  function build(records) {
    const [MiniSearch, core] = dependencies();
    const files = {};
    function save(value, catalog = false) {
      const text = JSON.stringify(value);
      check(Buffer.byteLength(text) <= limit);
      const hash = require("node:crypto").createHash("sha256").update(text).digest("hex");
      files[catalog ? "catalog.json" : hash + ".json"] = text;
      return hash;
    }
    // Core owns all normalization, concept expansion and field order. Record each
    // token's first insertion to reproduce the vendor radix tree's traversal and
    // floating point addition order even when a prefix spans multiple files.
    const order = new Map();
    let indexer;
    class Capture extends MiniSearch {
      constructor(options) { super(options); this.optionsForBuild = options; indexer = this; }
      add(row) {
        for (const name of this.optionsForBuild.fields) {
          for (const word of this.optionsForBuild.tokenize(row[name])) {
            if (!order.has(word)) order.set(word, order.size);
          }
        }
        super.add(row);
      }
    }
    check(Array.isArray(records) && records.length <= 10000 && records.every(validRow));
    core.create(Capture, records);
    const {index, documentIds, ...meta} = indexer.toJSON();
    const rows = records.map((record, id) => {
      check(record.id === documentIds[id]);
      return [record.id, record.date, record.scope, save(record)];
    });
    // Sort by UTF-16 code units, identically on the builder and browser.
    index.sort(([a], [b]) => a < b ? -1 : a > b ? 1 : 0);
    const ranges = [];
    let chunk = [], bytes = 2;
    function flush() {
      if (chunk.length) ranges.push([chunk[0][0], chunk[chunk.length - 1][0], save(chunk)]);
      chunk = [];
      bytes = 2;
    }
    for (const [word, data] of index) {
      check(order.has(word));
      const entry = [word, data, order.get(word)];
      const size = Buffer.byteLength(JSON.stringify(entry)) + 1;
      if (bytes + size > 6200) flush();
      chunk.push(entry);
      bytes += size;
    }
    flush();
    save({version: 1, rows, ranges, meta}, true);
    return files;
  }

  async function read(url, hash) {
    check(digest(hash));
    const abort = new AbortController();
    const timer = setTimeout(() => abort.abort(), 15000);
    try {
      const response = await host.fetch(url, {credentials: "omit", mode: "same-origin",
        redirect: "error", referrerPolicy: "no-referrer", signal: abort.signal});
      check(response.ok);
      const stream = response.body.getReader();
      const parts = [];
      let length = 0;
      try {
        while (true) {
          const {done, value} = await stream.read();
          if (done) break;
          length += value.byteLength;
          if (length > limit) { await stream.cancel(); throw Error("Search file too large"); }
          parts.push(value);
        }
      } finally { stream.releaseLock(); }
      const raw = new Uint8Array(length);
      let offset = 0;
      for (const part of parts) { raw.set(part, offset); offset += part.byteLength; }
      const bytes = await host.crypto.subtle.digest("SHA-256", raw);
      check(Array.from(new Uint8Array(bytes), n => n.toString(16).padStart(2, "0")).join("") === hash);
      return JSON.parse(new TextDecoder("utf-8", {fatal: true}).decode(raw));
    } finally { clearTimeout(timer); }
  }

  // Bound concurrency across page loads and overlapping queries. Only verified
  // objects enter the LRU. A failed fetch must be retriable in this same engine.
  function cache(base) {
    const objects = new Map(), pending = new Map(), waiting = [];
    let active = 0;
    function schedule() {
      if (active < 4 && waiting.length) { active++; waiting.shift()(); }
    }
    async function fetchPart(hash) {
      await new Promise(resolve => { waiting.push(resolve); schedule(); });
      try {
        const value = await read(new URL(hash + ".json", base), hash);
        objects.set(hash, value);
        if (objects.size > 128) objects.delete(objects.keys().next().value);
        return value;
      } finally { pending.delete(hash); active--; schedule(); }
    }
    return function get(hash) {
      check(digest(hash));
      if (objects.has(hash)) {
        const value = objects.get(hash);
        objects.delete(hash);
        objects.set(hash, value);
        return value;
      }
      if (!pending.has(hash)) pending.set(hash, fetchPart(hash));
      return pending.get(hash);
    };
  }

  function select(core, ranges, query) {
    const needed = new Set();
    if (/^\d{4}-\d{2}(?:-\d{2})?$/.test(core.normalize(query))) return needed;
    const words = core.tokenize(core.concepts(query));
    for (const word of new Set(core.tokenize(words.join(" ")))) {
      // Same prefix rule as SiteSearchCore. U+FFFF cannot occur in a token.
      const prefix = word.length >= 3 || /^[\p{Script=Hangul}]{2,}$/u.test(word);
      const through = prefix ? word + "\uffff" : word;
      let lo = 0, hi = ranges.length;
      while (lo < hi) {
        const mid = (lo + hi) >>> 1;
        if (ranges[mid][1] < word) lo = mid + 1;
        else hi = mid;
      }
      for (let i = lo; i < ranges.length && ranges[i][0] <= through; i++) needed.add(ranges[i][2]);
    }
    return needed;
  }

  async function open(root, catalogSha) {
    const [MiniSearch, core] = dependencies();
    const base = new URL("assets/search-index/", root);
    check(base.origin === host.location.origin && /^https?:$/.test(base.protocol) && digest(catalogSha));
    const catalog = await read(new URL("catalog.json?v=" + catalogSha, base), catalogSha);
    const {rows, ranges, meta} = catalog;
    check(catalog.version === 1 && Array.isArray(rows) && rows.length <= 10000 &&
      Array.isArray(ranges) && meta.serializationVersion === 2 && meta.documentCount === rows.length);
    const links = new Map(), get = cache(base), issued = new WeakSet();
    const documentIds = {};
    const headers = rows.map(([id, date, scope, hash], i) => {
      check([id, date, scope].every(x => typeof x === "string") && digest(hash) && !links.has(id));
      documentIds[i] = id;
      links.set(id, hash);
      return Object.freeze({id, date, scope});
    });
    ranges.forEach(([first, last, hash], i) => check(typeof first === "string" &&
      typeof last === "string" && first <= last && (!i || ranges[i - 1][1] < first) && digest(hash)));

    // Preserve the full corpus's counts, lengths and averages for BM25. Only
    // postings that cannot contribute to this query are omitted. The vendor
    // instance is local to the synchronous core call, even for concurrent searches.
    let selected;
    class Partial {
      constructor(options) { this.options = options; }
      add() {} // document metadata was indexed at publication
      search(...args) {
        return MiniSearch.loadJS({...meta, documentIds, index: selected}, this.options).search(...args);
      }
    }
    const oracle = await core.createAsync(Partial, headers, {batchSize: 100});
    return Object.freeze({
      async search(query, scope = "all") {
        const hashes = select(core, ranges, query);
        const postings = await Promise.all(Array.from(hashes, get));
        selected = postings.flat().sort((a, b) => a[2] - b[2]);
        try {
          const result = oracle.search(query, scope);
          result.forEach(Object.freeze);
          issued.add(result);
          return Object.freeze(result);
        } finally { selected = undefined; }
      },
      async page(results, start, count = 10) {
        check(issued.has(results) && Number.isSafeInteger(start) && start >= 0 &&
          Number.isSafeInteger(count) && count > 0 && count <= 10);
        return Promise.all(results.slice(start, start + count).map(async header => {
          const row = await get(links.get(header.id));
          check(validRow(row) && row.id === header.id && row.scope === header.scope && row.date === header.date);
          return Object.hasOwn(header, "score") ? {...row, score: header.score} : {...row};
        }));
      }
    });
  }

  if (node) {
    module.exports = {build, open};
    if (require.main === module) {
      const input = JSON.parse(require("node:fs").readFileSync(0, "utf8"));
      process.stdout.write(JSON.stringify(build(input)));
    }
  } else host.SiteSearchIndex = Object.freeze({open});
})(globalThis);
