"use strict";
const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const subject = require("../reader-insights.js");
const clone = value => JSON.parse(JSON.stringify(value));
const articles = [
  { id: "review-one", title: "Review", path: "/AI_Tech_Review/reviews/review-one/", topic: "review", publishedAt: "2026-11-01", category: "AI Research", categoryLabel: "AI 연구", contentLanguage: "ko" },
  { id: "lecture:lecture-one", title: "Lecture", path: "/AI_Tech_Review/archive/files/lecture-one.pdf", topic: "lecture", publishedAt: "2026-11-02", category: null, categoryLabel: "미분류", contentLanguage: "ko" }
];
const catalog = { version: 1, language: "ko", scope: "/AI_Tech_Review/", apiBase: "https://api.infant83.io", articles };
const raw = {
  ok: true, since: "2026-11-10T09:00:00.000Z", activitySince: "2026-11-12", generatedAt: "2026-11-15T02:00:00.000Z",
  range: { period: "7d", from: "2026-11-09", to: "2026-11-15" },
  coverage: { timezone: "Asia/Seoul", collectionStartedOn: "2026-11-10", activityRecordedFrom: "2026-11-12", firstDayMayBePartial: true, todayPartial: true, outageHistoryAvailable: false },
  articles: [{ id: "review-one", periodOpens: 3 }, { id: "lecture:lecture-one", periodOpens: 2 }],
  daily: [{ day: "2026-11-11", articleId: "review-one", opens: 1 }, { day: "2026-11-14", articleId: "review-one", opens: 2 }, { day: "2026-11-15", articleId: "lecture:lecture-one", opens: 2 }],
  limits: { maxArticles: 500, maxDays: 90, maxRows: 10000, maxBytes: 750000 }
};
const discoveryRaw = { ok: true, since: raw.since, range: raw.range, articles: articles.map((row, index) => ({ id: row.id, opens: 30, likes: index ? 7 : 2, shares: 0, copies: 0, periodOpens: index ? 2 : 4, periodLikes: 1 })) };
const parsed = () => subject.validateInsights(clone(raw), "7d", catalog);
const joined = () => subject.validateDiscovery(clone(discoveryRaw), parsed(), catalog);
test("only public scoped paths and the fixed origin enter the catalog", () => {
  assert.equal(subject.validateCatalog(clone(catalog)).articles.length, 2);
  for (const path of ["javascript:alert(1)", "https://evil.example/", "/AI_Tech_Review/reviews/../x/", "/AI_Tech_Review//reviews/a", "/AI_Tech_Review/reviews/%2e%2e/x", "/AI_Tech_Review/reviews/a/?x=1"]) {
    const bad = clone(catalog); bad.articles[0].path = path; assert.throws(() => subject.validateCatalog(bad));
  }
  const lecture = clone(catalog); lecture.articles[1].category = "inferred"; assert.throws(() => subject.validateCatalog(lecture));
  const api = clone(catalog); api.apiBase = "https://other.example"; assert.throws(() => subject.validateCatalog(api));
});
test("daily, article and category sums agree for every type filter", () => {
  for (const [kind, expected, groups, expectedLikes] of [["all", 5, 2, 9], ["review", 3, 1, 2], ["lecture", 2, 1, 7]]) {
    const result = subject.summarize(catalog, parsed(), joined(), kind);
    assert.equal(result.total, expected); assert.equal(result.categories.length, groups);
    assert.equal(result.totalLikes, expectedLikes);
    assert.equal(result.categories.reduce((sum, row) => sum + row.opens, 0), expected);
    assert.equal(result.daily.reduce((sum, row) => sum + (row.opens || 0), 0), expected);
    if (kind === "lecture") assert.equal(result.categories[0].key, "unclassified");
  }
});
test("uncollected, pre-retention, retained zero and partial days stay distinct", () => {
  const days = subject.summarize(catalog, parsed(), joined(), "all").daily;
  assert.deepEqual(days.map(day => [day.day, day.opens, day.state]), [
    ["2026-11-09", null, "uncollected"], ["2026-11-10", null, "incomplete"], ["2026-11-11", 1, "incomplete"],
    ["2026-11-12", 0, "first"], ["2026-11-13", 0, "recorded"], ["2026-11-14", 2, "recorded"], ["2026-11-15", 2, "today"]
  ]);
});
test("unknown, duplicate, absent IDs and inconsistent totals are visible failures", () => {
  for (const change of [value => value.articles.pop(), value => value.articles.push(value.articles[0]), value => value.articles[0].id = "unknown", value => value.articles[0].periodOpens++, value => value.daily.push(value.daily[0]), value => value.daily[0].opens = -1, value => value.daily[0].articleId = "unknown", value => value.daily[0].day = "2026-11-08"]) {
    const value = clone(raw); change(value); assert.throws(() => subject.validateInsights(value, "7d", catalog));
  }
});
test("range, KST date, coverage and hard response bounds are checked", () => {
  for (const change of [value => value.range.period = "30d", value => value.range.from = "2026-11-10", value => value.generatedAt = "2026-11-14T14:00:00Z", value => value.coverage.timezone = "UTC", value => value.coverage.activityRecordedFrom = "2026-11-11", value => value.coverage.todayPartial = false, value => value.limits.maxRows = 10001]) {
    const value = clone(raw); change(value); assert.throws(() => subject.validateInsights(value, "7d", catalog));
  }
  assert.equal(subject.kstDay("2026-11-14T16:00:00Z"), "2026-11-15"); assert.equal(subject.validDay("2026-02-30"), false);
});
test("likes rank current retained likes while opens keep the shared snapshot", () => {
  const values = subject.summarize(catalog, parsed(), joined(), "all");
  assert.equal(subject.ranked(values.articles, "likes")[0].id, "lecture:lecture-one");
  assert.equal(subject.ranked(values.articles, "opens")[0].id, "review-one");
  assert.equal(values.articles[0].opens, 3);
  const wrongRange = clone(discoveryRaw); wrongRange.range = { ...wrongRange.range, from: "2026-11-10" };
  assert.throws(() => subject.validateDiscovery(wrongRange, parsed(), catalog));
  const missing = clone(discoveryRaw); missing.articles.pop(); assert.throws(() => subject.validateDiscovery(missing, parsed(), catalog));
});
test("total likes remain current across period changes and decline when a like is removed", () => {
  const initial = subject.summarize(catalog, parsed(), joined(), "all");
  const longer = clone(raw); longer.range = { period: "30d", from: "2026-10-17", to: "2026-11-15" };
  const longerInsights = subject.validateInsights(longer, "30d", catalog);
  const longerDiscovery = clone(discoveryRaw); longerDiscovery.range = longer.range;
  // Period likes are deliberately different. The current retained count is unchanged.
  longerDiscovery.articles.forEach(row => { row.periodLikes = 0; });
  const current = subject.validateDiscovery(longerDiscovery, longerInsights, catalog);
  assert.equal(subject.summarize(catalog, longerInsights, current, "all").totalLikes, initial.totalLikes);
  longerDiscovery.articles[1].likes--;
  const unliked = subject.validateDiscovery(longerDiscovery, longerInsights, catalog);
  assert.equal(subject.summarize(catalog, longerInsights, unliked, "all").totalLikes, 8);
  assert.equal(subject.summarize(catalog, longerInsights, unliked, "review").totalLikes, 2);
});
test("like totals keep a real zero and reject an overflowing aggregate", () => {
  const zero = clone(discoveryRaw); zero.articles.forEach(row => { row.likes = 0; });
  assert.equal(subject.summarize(catalog, parsed(), subject.validateDiscovery(zero, parsed(), catalog), "all").totalLikes, 0);
  const overflow = clone(discoveryRaw); overflow.articles[0].likes = Number.MAX_SAFE_INTEGER; overflow.articles[1].likes = 1;
  const current = subject.validateDiscovery(overflow, parsed(), catalog);
  assert.throws(() => subject.summarize(catalog, parsed(), current, "all"), /invalid_count/);
  // Each filtered value remains a safe count even though their combined total is not.
  assert.equal(subject.summarize(catalog, parsed(), current, "review").totalLikes, Number.MAX_SAFE_INTEGER);
});
test("bounded streamed responses reject oversized and failed requests", async () => {
  await assert.rejects(subject.jsonResponse(new Response("{}", { status: 503 }), 100));
  await assert.rejects(subject.jsonResponse(new Response("123456"), 5));
  await assert.rejects(subject.jsonResponse(new Response("{}", { headers: { "content-length": "1000" } }), 100));
  assert.deepEqual(await subject.jsonResponse(new Response('{"ok":true}'), 100), { ok: true });
});
test("zero counts remain in the complete table model without an invented popular ranking", () => {
  const allZero = articles.map(row => ({ ...row, opens: 0, likes: 0 }));
  for (const metric of ["opens", "likes"]) {
    assert.deepEqual(subject.popularArticles(allZero, metric), []);
    assert.equal(subject.ranked(allZero, metric).length, 2);
    const one = allZero.map((row, index) => ({ ...row, [metric]: index }));
    assert.equal(subject.popularArticles(one, metric).length, 1);
    assert.equal(subject.popularArticles(one, metric)[0].id, "lecture:lecture-one");
  }
});
test("a retained daily zero from non-open activity is valid and remains zero in every summary", () => {
  const zero = clone(raw);
  zero.articles = articles.map(row => ({ id: row.id, periodOpens: 0 }));
  zero.daily = [{ day: "2026-11-14", articleId: "review-one", opens: 0 }];
  const insights = subject.validateInsights(zero, "7d", catalog);
  for (const kind of ["all", "review", "lecture"]) {
    const summary = subject.summarize(catalog, insights, joined(), kind);
    assert.equal(summary.total, 0);
    assert.equal(summary.daily.find(row => row.day === "2026-11-14").opens, 0);
    assert.equal(summary.daily.find(row => row.day === "2026-11-14").state, "recorded");
    assert.equal(subject.popularArticles(summary.articles, "opens").length, 0);
    assert.ok(summary.articles.every(row => row.opens === 0));
  }
});

// Run the shipped startup and change handlers against a small DOM, rather than
// calling summarize directly: a failed derived total must hide an earlier scope.
async function mountedInsights(insightsValue, discoveryValue, { summaryMarkup = true, visibility = "visible", online = true, fetchBehavior } = {}) {
  class Element {
    constructor() { this.children = []; this.dataset = {}; this.style = {}; this.attributes = {}; this.listeners = new Map(); this.textContent = ""; this.value = ""; }
    setAttribute(key, value) { this.attributes[key] = String(value); }
    getAttribute(key) { return this.attributes[key] || null; }
    appendChild(child) { this.children.push(child); return child; }
    replaceChildren(...children) { this.children = children; }
    contains(child) { return this === child || this.children.some(item => item && typeof item.contains === "function" && item.contains(child)); }
    addEventListener(type, listener) { this.listeners.set(type, listener); }
    emit(type) { return this.listeners.get(type)?.({ preventDefault() {} }); }
    get selectedIndex() { return this.options.findIndex(option => option.value === this.value); }
  }
  const nodes = new Map(), get = id => {
    if (!nodes.has(id)) nodes.set(id, new Element());
    return nodes.get(id);
  };
  get("reader-insights-config").textContent = JSON.stringify(catalog);
  get("insights-language").setAttribute("href", "/AI_Tech_Review/en/insights/");
  for (const [id, options, selected] of [
    ["period", ["7d", "30d", "90d"], "7d"],
    ["kind", ["all", "review", "lecture"], "all"],
    ["ranking", ["opens", "likes"], "opens"]
  ]) {
    const select = get("insights-" + id); select.options = options.map(value => ({ value, textContent: value })); select.value = selected;
  }
  for (const id of ["popular", "categories", "daily", "article-table", "category-table", "daily-table"]) get("insights-results").appendChild(get("insights-" + id));
  const fetches = [], timers = new Map(), windowListeners = new Map(), documentListeners = new Map();
  let now = 0, timerID = 0;
  const later = (callback, delay = 0) => { const id = ++timerID; timers.set(id, { at: now + delay, callback }); return id; };
  const clear = id => timers.delete(id);
  const flush = () => new Promise(resolve => setImmediate(resolve));
  async function advance(milliseconds) {
    const target = now + milliseconds;
    while (true) {
      const due = [...timers].filter(([, timer]) => timer.at <= target).sort((a, b) => a[1].at - b[1].at || a[0] - b[0])[0];
      if (!due) break;
      now = due[1].at; timers.delete(due[0]); due[1].callback(); await flush();
    }
    now = target; await flush();
  }
  class ClockDate extends Date { constructor(...args) { super(...(args.length ? args : [now])); } static now() { return now; } }
  const listen = target => (type, callback) => { if (!target.has(type)) target.set(type, []); target.get(type).push(callback); };
  const emit = (target, type, event = {}) => { for (const listener of target.get(type) || []) listener(event); };
  const reply = body => ({ ok: true, headers: { get() { return null; } }, text: async () => JSON.stringify(body) });
  const optionalSummary = new Set(["insights-total-opens", "insights-total-likes", "insights-total-articles"]);
  const find = id => !summaryMarkup && optionalSummary.has(id) ? null : get(id);
  const context = {
    document: { readyState: "complete", visibilityState: visibility, prerendering: false, activeElement: null, documentElement: new Element(), getElementById: find, createElement: () => new Element(), createElementNS: () => new Element(), addEventListener: listen(documentListeners) },
    window: { addEventListener: listen(windowListeners) }, navigator: { onLine: online }, localStorage: { getItem() { return null; }, setItem() {} },
    location: { href: "https://infant83.io/AI_Tech_Review/insights/?kind=review" }, history: { replaceState() {} },
    URL, TextEncoder, TextDecoder, AbortController, Intl, Date: ClockDate, setTimeout: later, clearTimeout: clear,
    fetch: async (url, options) => {
      fetches.push({ url, options });
      if (fetchBehavior) {
        const custom = fetchBehavior(url, options, fetches.length, reply);
        if (custom !== undefined) return await custom;
      }
      const body = url.includes("/v1/insights?") ? insightsValue : discoveryValue;
      return reply(typeof body === "function" ? body(url) : body);
    }
  };
  vm.runInNewContext(fs.readFileSync(require.resolve("../reader-insights.js"), "utf8"), context);
  await flush();
  return { get: id => find("insights-" + id), fetches, advance, flush, reply, context, timers,
    emitWindow: (type, event) => emit(windowListeners, type, event), emitDocument: (type, event) => emit(documentListeners, type, event) };
}

test("kind and ranking change handlers hide stale scope after likes or opens sum overflow", async () => {
  for (const metric of ["likes", "opens"]) {
    const recorded = clone(raw), discovery = clone(discoveryRaw);
    if (metric === "likes") {
      discovery.articles[0].likes = Number.MAX_SAFE_INTEGER; discovery.articles[1].likes = 1;
    } else {
      recorded.articles = [{ id: "review-one", periodOpens: Number.MAX_SAFE_INTEGER }, { id: "lecture:lecture-one", periodOpens: 1 }];
      recorded.daily = [{ day: "2026-11-14", articleId: "review-one", opens: Number.MAX_SAFE_INTEGER }, { day: "2026-11-15", articleId: "lecture:lecture-one", opens: 1 }];
    }
    const ui = await mountedInsights(recorded, discovery), get = ui.get;
    assert.equal(get("status").dataset.state, "ready", metric);
    assert.equal(get("results").hidden, false);
    assert.notEqual(get("total-" + metric).textContent, "—");
    get("kind").value = "all";
    assert.doesNotThrow(() => get("kind").emit("change"), metric);
    assert.equal(get("status").dataset.state, "error");
    assert.equal(get("results").hidden, true);
    assert.equal(get("range").textContent, "");
    assert.match(get("status").textContent, /미확인 값은 0으로 표시하지 않습니다/);
    for (const id of ["total-opens", "total-likes", "total-articles"]) assert.equal(get(id).textContent, "—");
    get("ranking").value = "likes";
    assert.doesNotThrow(() => get("ranking").emit("change"));
    assert.equal(get("results").hidden, true);
    assert.equal(get("status").dataset.state, "error");
    // A later valid filter can render from the already checked read-only snapshot.
    get("kind").value = "review"; get("kind").emit("change");
    assert.equal(get("status").dataset.state, "ready");
    assert.equal(get("results").hidden, false);
    assert.equal(ui.fetches.length, 2);
    assert.ok(ui.fetches.every(call => call.options.method === "GET" && call.options.credentials === "omit" && call.options.body === undefined));
  }
});
test("cached earlier insights markup keeps charts working without the new summary fields", async () => {
  const ui = await mountedInsights(clone(raw), clone(discoveryRaw), { summaryMarkup: false }), get = ui.get;
  assert.equal(get("total-likes"), null);
  assert.equal(get("status").dataset.state, "ready");
  assert.equal(get("results").hidden, false);
  get("kind").value = "all"; assert.doesNotThrow(() => get("kind").emit("change"));
  assert.equal(get("status").dataset.state, "ready");
  assert.match(get("status").textContent, /현재 총 좋아요 9개/);
  assert.equal(get("results").hidden, false);
  const overflow = clone(discoveryRaw); overflow.articles[0].likes = Number.MAX_SAFE_INTEGER; overflow.articles[1].likes = 1;
  const failed = await mountedInsights(clone(raw), overflow, { summaryMarkup: false });
  failed.get("kind").value = "all"; assert.doesNotThrow(() => failed.get("kind").emit("change"));
  assert.equal(failed.get("status").dataset.state, "error"); assert.equal(failed.get("results").hidden, true);
  assert.equal(ui.fetches.length, 2); assert.equal(failed.fetches.length, 2);
});


test("visible online statistics refresh once per minute using only aggregate GETs", async () => {
  const ui = await mountedInsights(clone(raw), clone(discoveryRaw));
  assert.equal(ui.fetches.length, 2);
  await ui.advance(59999); assert.equal(ui.fetches.length, 2);
  await ui.advance(1); assert.equal(ui.fetches.length, 4);
  await ui.advance(60000); assert.equal(ui.fetches.length, 6);
  assert.ok(ui.fetches.every(({ options }) => options.method === "GET" && options.credentials === "omit" && options.cache === "no-store" && options.body === undefined));
});

test("hidden, offline and pagehide views stop refresh; returning events coalesce into one query", async () => {
  const ui = await mountedInsights(clone(raw), clone(discoveryRaw));
  await ui.advance(1000);
  ui.context.document.visibilityState = "hidden"; ui.emitDocument("visibilitychange");
  await ui.advance(180000); assert.equal(ui.fetches.length, 2);
  ui.context.document.visibilityState = "visible";
  ui.emitDocument("visibilitychange"); ui.emitWindow("focus"); ui.emitWindow("pageshow"); await ui.flush();
  assert.equal(ui.fetches.length, 4);
  ui.context.navigator.onLine = false; ui.emitWindow("offline");
  await ui.advance(180000); assert.equal(ui.fetches.length, 4);
  ui.context.navigator.onLine = true; ui.emitWindow("online"); ui.emitWindow("focus"); await ui.flush();
  assert.equal(ui.fetches.length, 6);
  ui.emitWindow("pagehide"); await ui.advance(180000); assert.equal(ui.fetches.length, 6);
  ui.emitWindow("pageshow", { persisted: true }); ui.emitWindow("focus"); await ui.flush();
  assert.equal(ui.fetches.length, 8);
});

test("initially hidden or offline views wait until eligible without recording events", async () => {
  for (const state of [{ visibility: "hidden" }, { online: false }]) {
    const ui = await mountedInsights(clone(raw), clone(discoveryRaw), state);
    assert.equal(ui.fetches.length, 0); await ui.advance(180000); assert.equal(ui.fetches.length, 0);
    ui.context.document.visibilityState = "visible"; ui.context.navigator.onLine = true;
    ui.emitDocument("visibilitychange"); ui.emitWindow("online"); await ui.flush();
    assert.equal(ui.fetches.length, 2); assert.equal(ui.get("status").dataset.state, "ready");
  }
});

test("automatic failures retain the last successful values and time with bounded backoff", async () => {
  let fail = false;
  const ui = await mountedInsights(clone(raw), clone(discoveryRaw), { fetchBehavior() { if (fail) throw Error("offline"); } });
  const total = ui.get("total-opens").textContent, range = ui.get("range").textContent;
  fail = true; await ui.advance(60000);
  assert.equal(ui.fetches.length, 4); assert.equal(ui.get("results").hidden, false);
  assert.equal(ui.get("total-opens").textContent, total); assert.equal(ui.get("range").textContent, range);
  assert.equal(ui.get("status").dataset.state, "stale"); assert.match(ui.get("status").textContent, /마지막 조회 결과/);
  ui.get("ranking").value = "likes"; ui.get("ranking").emit("change");
  assert.equal(ui.get("status").dataset.state, "stale", "a filter render must retain the stale warning");
  await ui.advance(119999); assert.equal(ui.fetches.length, 4);
  fail = false; await ui.advance(1); assert.equal(ui.fetches.length, 6);
  assert.equal(ui.get("status").dataset.state, "ready");
  await ui.advance(60000); assert.equal(ui.fetches.length, 8);
});

test("automatic queries do not clear results in flight and cannot overlap", async () => {
  const waiting = [];
  const ui = await mountedInsights(clone(raw), clone(discoveryRaw), { fetchBehavior(url, options, index) {
    if (index > 2) return new Promise(resolve => waiting.push({ url, options, resolve }));
  } });
  const range = ui.get("range").textContent;
  await ui.advance(60000); assert.equal(waiting.length, 2);
  ui.emitWindow("focus"); ui.emitDocument("visibilitychange"); await ui.flush();
  assert.equal(ui.fetches.length, 4); assert.equal(ui.get("results").hidden, false);
  assert.equal(ui.get("range").textContent, range);
  for (const row of waiting) row.resolve(ui.reply(row.url.includes("/v1/insights?") ? clone(raw) : clone(discoveryRaw)));
  await ui.flush(); assert.equal(ui.get("status").dataset.state, "ready");
});

test("focused result links remain intact until focus leaves before an automatic redraw", async () => {
  const discovery = clone(discoveryRaw);
  const ui = await mountedInsights(clone(raw), discovery);
  const link = ui.get("popular").children[0].children[0].children[0].children[0];
  ui.context.document.activeElement = link;
  const total = ui.get("total-likes").textContent, range = ui.get("range").textContent;
  discovery.articles[0].likes = 8;
  await ui.advance(60000);
  assert.equal(ui.get("total-likes").textContent, total); assert.equal(ui.get("range").textContent, range);
  assert.equal(ui.get("popular").children[0].children[0].children[0].children[0], link);
  ui.context.document.activeElement = null; ui.get("results").emit("focusout"); await ui.advance(0);
  assert.equal(ui.get("total-likes").textContent, "8");
  assert.equal(ui.get("status").dataset.state, "ready");
});

test("filter changes abort an older query and late responses cannot restore its scope", async () => {
  const waiting = [];
  const ui = await mountedInsights(clone(raw), clone(discoveryRaw), { fetchBehavior(url, options, index) {
    if (index > 2 && index <= 4) return new Promise(resolve => waiting.push({ url, options, resolve }));
    if (index > 4) {
      const range = { period: "30d", from: "2026-10-17", to: "2026-11-15" };
      return ui.reply(url.includes("/v1/insights?") ? { ...clone(raw), range } : { ...clone(discoveryRaw), range });
    }
  } });
  await ui.advance(60000); assert.equal(waiting.length, 2);
  ui.get("period").value = "30d"; await ui.get("period").emit("change");
  assert.ok(waiting.every(row => row.options.signal.aborted));
  assert.match(ui.get("range").textContent, /2026-10-17/);
  for (const row of waiting) row.resolve(ui.reply(row.url.includes("/v1/insights?") ? clone(raw) : clone(discoveryRaw)));
  await ui.flush(); assert.match(ui.get("range").textContent, /2026-10-17/);
  assert.equal(ui.fetches.length, 6);
});

test("a fresh KST day updates the range without a new page load", async () => {
  let changed = false;
  const nextRange = { period: "7d", from: "2026-11-10", to: "2026-11-16" };
  const ui = await mountedInsights(() => changed ? { ...clone(raw), range: nextRange, generatedAt: "2026-11-15T15:00:01Z" } : clone(raw), () => changed ? { ...clone(discoveryRaw), range: nextRange } : clone(discoveryRaw));
  changed = true; await ui.advance(60000);
  assert.equal(ui.get("status").dataset.state, "ready");
  assert.match(ui.get("range").textContent, /2026-11-10 — 2026-11-16/);
});


test("a hidden in-flight initial query is cancelled and eligible return retries immediately", async () => {
  const waiting = [];
  const ui = await mountedInsights(clone(raw), clone(discoveryRaw), { fetchBehavior(url, options, index) {
    if (index <= 2) return new Promise(resolve => waiting.push({ url, options, resolve }));
  } });
  assert.equal(ui.fetches.length, 2); await ui.advance(100);
  ui.context.document.visibilityState = "hidden"; ui.emitDocument("visibilitychange");
  assert.ok(waiting.every(row => row.options.signal.aborted));
  ui.context.document.visibilityState = "visible"; ui.emitDocument("visibilitychange"); await ui.flush();
  assert.equal(ui.fetches.length, 4); assert.equal(ui.get("status").dataset.state, "ready");
  for (const row of waiting) row.resolve(ui.reply(row.url.includes("/v1/insights?") ? { ...clone(raw), articles: [] } : clone(discoveryRaw)));
  await ui.flush(); assert.equal(ui.get("status").dataset.state, "ready");
});
