"use strict";
const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const source = fs.readFileSync(require.resolve("../reader-activity.js"), "utf8");
const SCOPE = "/AI_Tech_Review/";
const EXCLUDE = "atr-metrics-excluded:" + SCOPE;
const VISITOR = "atr-reader-metrics-visitor:" + SCOPE;
const PULSE = "atr-presence-pulse:" + SCOPE;
const ID = "11111111-1111-4111-8111-111111111111";
const START = Date.parse("2026-11-30T09:00:00Z");
const good = (activeBrowsers = 7, extra = {}) => ({ ok: true, activeBrowsers, windowSeconds: 180, limited: false, generatedAt: "2026-11-30T09:00:00.000Z", ...extra });
const flush = () => new Promise(resolve => setImmediate(resolve));
function response(body, options = {}) {
  return { ok: options.ok !== false, headers: { get(name) { return name.toLowerCase() === "content-length" ? options.length || null : null; } },
    text: async () => options.raw === undefined ? JSON.stringify(body) : options.raw,
    ...(options.stream ? { body: options.stream } : {}) };
}
async function mounted({ values = new Map(), navigator = {}, hidden = false, prerendering = false, frame = false, protocol = "https:", pathname = SCOPE, footer = true, language = "ko", fetchBehavior, storageThrows = false } = {}) {
  class Element {
    constructor(tag) { this.tagName = tag; this.children = []; this.dataset = {}; this.attributes = {}; this.listeners = new Map(); this.textContent = ""; this.checked = false; }
    appendChild(child) { this.children.push(child); return child; }
    setAttribute(key, value) { this.attributes[key] = String(value); }
    addEventListener(type, listener) { this.listeners.set(type, listener); }
    emit(type) { return this.listeners.get(type)?.({ target: this }); }
  }
  const footerNode = new Element("footer"), timers = new Map(), windowListeners = new Map(), documentListeners = new Map(), fetches = [];
  let now = START, timerID = 0, randomCalls = 0;
  const listen = target => (type, callback) => { if (!target.has(type)) target.set(type, []); target.get(type).push(callback); };
  const emit = (target, type, event = {}) => { for (const callback of target.get(type) || []) callback(event); };
  const later = (callback, delay = 0) => { const id = ++timerID; timers.set(id, { at: now + delay, callback }); return id; };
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
  class Event { constructor(type) { this.type = type; } }
  const context = {
    document: { documentElement: { lang: language }, visibilityState: hidden ? "hidden" : "visible", prerendering, createElement: tag => new Element(tag), querySelector: selector => selector === "footer" && footer ? footerNode : null, addEventListener: listen(documentListeners) },
    window: { addEventListener: listen(windowListeners), dispatchEvent: event => emit(windowListeners, event.type, event) },
    navigator: { onLine: true, ...navigator }, location: { protocol, pathname, origin: "https://infant83.io" },
    localStorage: { getItem(key) { if (storageThrows === true || storageThrows === "read") throw Error("unavailable"); return values.get(key) ?? null; }, setItem(key, value) { if (storageThrows) throw Error("unavailable"); values.set(key, String(value)); }, removeItem(key) { if (storageThrows) throw Error("unavailable"); values.delete(key); } },
    crypto: { randomUUID() { randomCalls++; return ID; } },
    Date: ClockDate, Intl, Event, AbortController, TextEncoder, TextDecoder, setTimeout: later, clearTimeout: id => timers.delete(id),
    fetch: async (url, options) => {
      fetches.push({ url, options });
      if (fetchBehavior) { const custom = fetchBehavior(url, options, fetches.length); if (custom !== undefined) return await custom; }
      return response(good());
    }
  };
  context.window.crypto = context.crypto; context.window.self = context.window; context.window.top = frame ? {} : context.window;
  vm.runInNewContext(source, context); await flush();
  const find = predicate => {
    const walk = node => predicate(node) ? node : node.children.map(walk).find(Boolean);
    return walk(footerNode);
  };
  const root = () => find(node => node.className === "atr-live-activity");
  return { context, values, fetches, advance, timers, randomCalls: () => randomCalls, root,
    value: () => find(node => node.dataset.activeBrowsers === "true"), control: () => find(node => node.dataset.excludeTraffic === "true"),
    status: () => find(node => node.className === "atr-activity-status"),
    emitWindow: (type, event) => emit(windowListeners, type, event), emitDocument: (type, event) => emit(documentListeners, type, event),
    setStorageFailure(value) { storageThrows = value; } };
}

test("presence uses one stable browser identifier and only the bounded presence route", async () => {
  const ui = await mounted();
  assert.equal(ui.fetches.length, 1); assert.equal(ui.randomCalls(), 1);
  assert.equal(ui.value().textContent, "7"); assert.equal(ui.root().dataset.state, "ready");
  assert.equal(ui.values.get(VISITOR), ID); assert.equal(ui.values.get(PULSE), String(START));
  const first = ui.fetches[0];
  assert.equal(first.url, "https://api.infant83.io/v1/presence"); assert.equal(first.options.method, "POST");
  assert.deepEqual(JSON.parse(first.options.body), { visitorId: ID });
  assert.equal(first.options.credentials, "omit"); assert.equal(first.options.cache, "no-store");
  await ui.advance(59999); assert.equal(ui.fetches.length, 1);
  await ui.advance(1); assert.equal(ui.fetches.length, 2); assert.equal(ui.randomCalls(), 1);
  assert.equal(JSON.parse(ui.fetches[1].options.body).visitorId, ID);
  assert.ok(ui.fetches.every(call => call.url.endsWith("/v1/presence") && !/devices|metrics|like|study|account|subscription/.test(call.url)));
});

test("a second tab shares the browser ID and reads during the recent pulse window", async () => {
  const values = new Map();
  const first = await mounted({ values }); const second = await mounted({ values });
  assert.equal(first.fetches[0].options.method, "POST");
  assert.equal(second.fetches[0].options.method, "GET"); assert.equal(second.fetches[0].options.body, undefined);
  assert.equal(second.randomCalls(), 0); assert.equal(second.context.window.ATRLTraffic.visitorId(), ID);
  await second.advance(60000); assert.equal(second.fetches[1].options.method, "POST");
  assert.equal(JSON.parse(second.fetches[1].options.body).visitorId, ID);
});

test("internal opt-out, GPC, DNT, webdriver and unavailable storage never submit presence", async () => {
  for (const options of [
    { values: new Map([[EXCLUDE, "1"]]) }, { navigator: { globalPrivacyControl: true } },
    { navigator: { doNotTrack: "1" } }, { navigator: { doNotTrack: "yes" } }, { navigator: { webdriver: true } }, { storageThrows: true }
  ]) {
    const ui = await mounted(options); await ui.advance(60000);
    assert.equal(ui.randomCalls(), 0);
    assert.ok(ui.fetches.length >= 1 && ui.fetches.every(call => call.options.method === "GET" && call.options.body === undefined));
    assert.equal(ui.context.window.ATRLTraffic.permitted(), options.storageThrows ? true : false);
  }
});

test("the explicit per-browser exclusion control preserves older IDs and uses no account writes", async () => {
  const ui = await mounted(); const previousID = ui.values.get(VISITOR);
  ui.control().checked = true; ui.control().emit("change"); await flush();
  assert.equal(ui.values.get(EXCLUDE), "1"); assert.equal(ui.values.get(VISITOR), previousID);
  assert.equal(ui.context.window.ATRLTraffic.excluded(), true); assert.equal(ui.control().checked, true);
  assert.equal(ui.fetches.at(-1).options.method, "GET");
  assert.equal(ui.context.window.ATRLTraffic.setExcluded("1"), false);
  ui.control().checked = false; ui.control().emit("change"); await flush();
  assert.equal(ui.values.has(EXCLUDE), false); assert.equal(ui.context.window.ATRLTraffic.excluded(), false);
  assert.ok(ui.fetches.every(call => call.url === "https://api.infant83.io/v1/presence"));
});

test("failed opt-out persistence restores the actual setting without claiming exclusion", async () => {
  const ui = await mounted(); const requests = ui.fetches.length;
  ui.setStorageFailure("write"); ui.control().checked = true; ui.control().emit("change"); await flush();
  assert.equal(ui.control().checked, false); assert.equal(ui.values.has(EXCLUDE), false);
  assert.equal(ui.context.window.ATRLTraffic.excluded(), false); assert.equal(ui.fetches.length, requests);
});

test("storage events propagate exclusion to other tabs while unrelated keys do not refresh", async () => {
  const values = new Map(), ui = await mounted({ values }); const before = ui.fetches.length;
  values.set(EXCLUDE, "1"); ui.emitWindow("storage", { key: "another-setting" }); await flush();
  assert.equal(ui.fetches.length, before);
  ui.emitWindow("storage", { key: EXCLUDE }); await flush();
  assert.equal(ui.control().checked, true); assert.equal(ui.context.window.ATRLTraffic.permitted(), false);
  assert.equal(ui.fetches.length, before + 1); assert.equal(ui.fetches.at(-1).options.method, "GET");
});

test("hidden, offline, prerendered and embedded pages make no initial request", async () => {
  for (const options of [{ hidden: true }, { navigator: { onLine: false } }, { prerendering: true }, { frame: true }]) {
    const ui = await mounted(options); assert.equal(ui.fetches.length, 0); await ui.advance(300000); assert.equal(ui.fetches.length, 0);
  }
  const ui = await mounted({ hidden: true });
  ui.context.document.visibilityState = "visible"; ui.emitDocument("visibilitychange"); ui.emitWindow("online"); ui.emitWindow("pageshow"); await flush();
  assert.equal(ui.fetches.length, 1);
});

test("hidden, offline and pagehide states stop timers until a visible online return", async () => {
  const ui = await mounted();
  ui.context.document.visibilityState = "hidden"; ui.emitDocument("visibilitychange"); await ui.advance(180000); assert.equal(ui.fetches.length, 1);
  ui.context.document.visibilityState = "visible"; ui.emitDocument("visibilitychange"); await flush(); assert.equal(ui.fetches.length, 2);
  ui.context.navigator.onLine = false; ui.emitWindow("offline"); await ui.advance(180000); assert.equal(ui.fetches.length, 2);
  ui.context.navigator.onLine = true; ui.emitWindow("online"); await flush(); assert.equal(ui.fetches.length, 3);
  ui.emitWindow("pagehide"); await ui.advance(180000); assert.equal(ui.fetches.length, 3);
  ui.emitWindow("pageshow"); await flush(); assert.equal(ui.fetches.length, 4);
});

test("exclusion aborts an earlier POST and a late response cannot replace the newer read", async () => {
  let complete;
  const ui = await mounted({ fetchBehavior(url, options, index) {
    if (index === 1) return new Promise(resolve => { complete = resolve; });
    return response(good(9));
  } });
  const signal = ui.fetches[0].options.signal;
  ui.context.window.ATRLTraffic.setExcluded(true); await flush();
  assert.equal(signal.aborted, true); assert.equal(ui.fetches.length, 2); assert.equal(ui.fetches[1].options.method, "GET");
  assert.equal(ui.value().textContent, "9");
  complete(response(good(1))); await flush();
  assert.equal(ui.value().textContent, "9"); assert.equal(ui.values.has(PULSE), false);
});

test("in-flight requests cannot overlap when return events arrive together", async () => {
  let complete;
  const ui = await mounted({ fetchBehavior() { return new Promise(resolve => { complete = resolve; }); } });
  ui.emitWindow("pageshow"); ui.emitWindow("online"); ui.emitDocument("visibilitychange"); await flush();
  assert.equal(ui.fetches.length, 1);
  complete(response(good())); await flush();
  await ui.advance(60000); assert.equal(ui.fetches.length, 2);
});

test("invalid body fields and malformed JSON are failures rather than invented zeros", async () => {
  const invalid = [
    good("7"), good(-1), good(1001), good(null), good(7, { ok: false }), good(7, { windowSeconds: 179 }),
    good(7, { generatedAt: "not-a-date" }), good(7, { limited: "false" }), good(7, { limited: true }),
    { ok: true, activeBrowsers: 7, windowSeconds: 180 },
  ];
  for (const body of invalid) {
    const ui = await mounted({ fetchBehavior() { return response(body); } });
    assert.equal(ui.root().dataset.state, "stale"); assert.equal(ui.value().textContent, "—"); assert.equal(ui.values.has(PULSE), false);
  }
  const malformed = await mounted({ fetchBehavior() { return response(null, { raw: "not-json" }); } });
  assert.equal(malformed.root().dataset.state, "stale");
});

test("the limited response is unavailable rather than a numeric count", async () => {
  const ui = await mounted({ fetchBehavior() { return response(good(null, { limited: true })); } });
  assert.equal(ui.root().dataset.state, "limited"); assert.equal(ui.value().textContent, "—"); assert.equal(ui.values.has(PULSE), false);
  await ui.advance(299999); assert.equal(ui.fetches.length,1);
  await ui.advance(1); assert.equal(ui.fetches.length,2);
});

test("an automatic failure preserves the previous count and check time with backoff", async () => {
  let fail = false;
  const ui = await mounted({ fetchBehavior() { if (fail) return response(null, { ok: false }); } });
  const before = ui.status().textContent; fail = true;
  await ui.advance(60000); assert.equal(ui.fetches.length, 2);
  assert.equal(ui.value().textContent, "7"); assert.equal(ui.root().dataset.state, "stale");
  assert.match(ui.status().textContent, /마지막 정상 확인/); assert.ok(ui.status().textContent.includes(before.replace(/^확인 /, "")));
  await ui.advance(119999); assert.equal(ui.fetches.length, 2);
  fail = false; await ui.advance(1); assert.equal(ui.fetches.length, 3); assert.equal(ui.root().dataset.state, "ready");
  await ui.advance(60000); assert.equal(ui.fetches.length, 4);
});

test("an abort deadline yields a recoverable stale state without a parallel request", async () => {
  const ui = await mounted({ fetchBehavior(url, options) {
    return new Promise((resolve, reject) => options.signal.addEventListener("abort", () => reject(Error("aborted"))));
  } });
  await ui.advance(7999); assert.equal(ui.fetches.length, 1);
  await ui.advance(1); assert.equal(ui.root().dataset.state, "stale"); assert.equal(ui.fetches.length, 1);
  await ui.advance(120000); assert.equal(ui.fetches.length, 2);
});

test("off-scope, non-web and footer-less pages do not collect presence", async () => {
  for (const options of [{ pathname: "/elsewhere/" }, { protocol: "file:" }]) {
    const ui = await mounted(options); assert.equal(ui.fetches.length, 0); assert.equal(ui.context.window.ATRLTraffic, undefined);
  }
  const noFooter = await mounted({ footer: false }); assert.equal(noFooter.fetches.length, 0); await noFooter.advance(180000); assert.equal(noFooter.fetches.length, 0);
});

test("oversized response bodies are rejected before applying a number or pulse", async () => {
  for (const raw of [" ".repeat(4097), JSON.stringify(good(7, { padding: "한".repeat(2000) }))]) {
    const ui = await mounted({ fetchBehavior() { return response(null, { raw }); } });
    assert.equal(ui.root().dataset.state, "stale"); assert.equal(ui.value().textContent, "—"); assert.equal(ui.values.has(PULSE), false);
  }
});

test("declared or streamed response overflow cancels the read without accepting partial JSON", async () => {
  const declared = await mounted({ fetchBehavior() { return response(good(), { length: "4097" }); } });
  assert.equal(declared.root().dataset.state, "stale"); assert.equal(declared.value().textContent, "—");
  let cancelled = false, reads = 0;
  const stream = { getReader() { return { async read() { reads++; return reads === 1 ? { done: false, value: new Uint8Array(4097) } : { done: true }; }, async cancel() { cancelled = true; } }; } };
  const streamed = await mounted({ fetchBehavior() { return response(good(), { stream }); } });
  assert.equal(streamed.root().dataset.state, "stale"); assert.equal(streamed.value().textContent, "—"); assert.equal(cancelled, true); assert.equal(reads, 1);
});


test("clearing storage in another tab synchronizes the exclusion checkbox before a new pulse", async () => {
  const values=new Map([[EXCLUDE,"1"]]);const ui=await mounted({values});
  assert.equal(ui.control().checked,true);assert.equal(ui.fetches[0].options.method,"GET");
  values.clear();ui.emitWindow("storage",{key:null});await flush();
  assert.equal(ui.control().checked,false);assert.equal(ui.context.window.ATRLTraffic.excluded(),false);
  assert.equal(ui.fetches.at(-1).options.method,"POST");
});

test("a server-excluded browser switches to public reads instead of displaying an invented zero", async()=>{
  const ui=await mounted({fetchBehavior(_url,options) { if(options.method==="POST")return response(good(null,{excluded:true})); }});
  assert.deepEqual(ui.fetches.map(c=>c.options.method),["POST","GET"]);
  assert.equal(ui.value().textContent,"7");
  await ui.advance(60000);assert.equal(ui.fetches.at(-1).options.method,"GET");
});

test("bounded streaming decodes split UTF-8 and rejects malformed bytes while releasing the reader", async () => {
  const bytes = new TextEncoder().encode(JSON.stringify(good(7, { note: "한" })));
  const split = bytes.findIndex(byte => byte >= 128) + 1;
  for (const [chunks, valid] of [[[bytes.slice(0, split), bytes.slice(split)], true], [[new Uint8Array([255])], false]]) {
    let index = 0, cancelled = false, released = false;
    const stream = { getReader() { return {
      async read() { return index < chunks.length ? { done: false, value: chunks[index++] } : { done: true }; },
      async cancel() { cancelled = true; }, releaseLock() { released = true; }
    }; } };
    const ui = await mounted({ fetchBehavior() { return response(good(), { stream }); } });
    assert.equal(ui.root().dataset.state, valid ? "ready" : "stale");
    assert.equal(ui.value().textContent, valid ? "7" : "—");
    assert.equal(cancelled, !valid); assert.equal(released, true);
  }
});
