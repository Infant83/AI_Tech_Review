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
async function mountedInsights(insightsValue, discoveryValue, { summaryMarkup = true } = {}) {
  class Element {
    constructor() { this.children = []; this.dataset = {}; this.style = {}; this.attributes = {}; this.listeners = new Map(); this.textContent = ""; this.value = ""; }
    setAttribute(key, value) { this.attributes[key] = String(value); }
    getAttribute(key) { return this.attributes[key] || null; }
    appendChild(child) { this.children.push(child); return child; }
    replaceChildren(...children) { this.children = children; }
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
  const fetches = [];
  const optionalSummary = new Set(["insights-total-opens", "insights-total-likes", "insights-total-articles"]);
  const find = id => !summaryMarkup && optionalSummary.has(id) ? null : get(id);
  const context = {
    document: { readyState: "complete", documentElement: new Element(), getElementById: find, createElement: () => new Element(), createElementNS: () => new Element() },
    window: { addEventListener() {} }, localStorage: { getItem() { return null; }, setItem() {} },
    location: { href: "https://infant83.io/AI_Tech_Review/insights/?kind=review" }, history: { replaceState() {} },
    URL, TextEncoder, TextDecoder, AbortController, Intl, setTimeout, clearTimeout,
    fetch: async (url, options) => {
      fetches.push({ url, options });
      const body = url.includes("/v1/insights?") ? insightsValue : discoveryValue;
      return { ok: true, headers: { get() { return null; } }, text: async () => JSON.stringify(body) };
    }
  };
  vm.runInNewContext(fs.readFileSync(require.resolve("../reader-insights.js"), "utf8"), context);
  await new Promise(resolve => setImmediate(resolve));
  return { get: id => find("insights-" + id), fetches };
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
