/* Run: NODE_PATH=<Playwright package directory> node --test this-file.cjs */
const { test, before, after } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const http = require('node:http');
const unitOnly = process.env.READER_UNIT_ONLY === '1';
const browserTest = unitOnly ? test.skip : test;
const chromium = unitOnly ? null : require('playwright').chromium;

const frontend = path.resolve(__dirname, '..');
const source = fs.readFileSync(path.join(frontend, 'reader-engagement.js'), 'utf8');
const workerSource = fs.readFileSync(path.join(frontend, 'sw.js'), 'utf8');
const metricsSummary = (articleId = null) => ({ ok: true, since: '2026-10-25T00:00:00.000Z',
  site: { visitors: 42, todayVisitors: 7, opens: 98, shares: 8, copies: 4, activeSubscribers: 3, subscriptionRegistrations: 2, articleNotificationsSent: 6 },
  article: articleId ? { id: articleId, opens: 11, shares: 3, copies: 2 } : null });
let server, origin, browser;

before(async () => {
  if (unitOnly) return;
  server = http.createServer((request, response) => {
    if (request.url.endsWith('reader-engagement.js')) {
      response.writeHead(200, { 'content-type': 'text/javascript' }); return response.end(source);
    }
    if (request.url.endsWith('reader-engagement.css')) {
      response.writeHead(200, { 'content-type': 'text/css' }); return response.end(fs.readFileSync(path.join(frontend, 'reader-engagement.css')));
    }
    const english = request.url.includes('/en/');
    const config = { scope: '/AI_Tech_Review/', apiBase: 'https://api.infant83.io', article: {
      id: '2026-10-23_test', title: 'Test article', path: '/AI_Tech_Review/reviews/2026-10-23_test/'
    }};
    response.writeHead(200, { 'content-type': 'text/html; charset=utf-8' });
    response.end(`<!doctype html><html lang="${english ? 'en' : 'ko'}"><head><meta name="viewport" content="width=device-width,initial-scale=1"><title>Test review</title><link rel="stylesheet" href="/reader-engagement.css"><style>body{margin:18px;font:16px system-ui}main{max-width:980px;margin:auto}header{display:flex;gap:12px;flex-wrap:wrap}article{min-height:160px}</style></head><body><header><a href="/AI_Tech_Review/">Agentic Tech Review Letters</a><span class="topbar-links">Existing links</span></header><main><article><h1>기존 기사 제목</h1><p>기존 본문을 유지합니다.</p></article><footer>Existing footer</footer></main><script id="reader-engagement-config" type="application/json">${JSON.stringify(config)}</script><script src="/reader-engagement.js" defer></script></body></html>`);
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  origin = `http://127.0.0.1:${server.address().port}`;
  browser = await chromium.launch({ headless: true, ...(process.env.PLAYWRIGHT_CHROMIUM_CHANNEL ? { channel: process.env.PLAYWRIGHT_CHROMIUM_CHANNEL } : {}) });
});
after(async () => {
  if (browser) await browser.close();
  if (server) await new Promise(resolve => server.close(resolve));
});

async function setup(options = {}) {
  const context = await browser.newContext({ viewport: { width: options.width || 390, height: options.height || 844 },
    userAgent: options.ios ? 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_4 like Mac OS X) AppleWebKit/605.1.15 Version/18.4 Mobile/15E148 Safari/604.1' : undefined });
  await context.addInitScript(({ standalone, permissionResult, shareMode }) => {
    window.__calls = [];
    window.__events = [];
    window.__permission = 'default';
    window.__localSubscription = null;
    const json = { endpoint: 'https://fcm.googleapis.com/fcm/send/test-endpoint', expirationTime: null, keys: { p256dh: 'test', auth: 'test' } };
    function subscription() { return { ...json, toJSON: () => json, unsubscribe: async () => { window.__events.push('unsubscribe'); window.__localSubscription = null; return true; } }; }
    window.PushManager = function () {};
    window.Notification = { get permission() { return window.__permission; }, requestPermission() {
      window.__events.push({ name: 'permission', active: navigator.userActivation.isActive });
      window.__permission = permissionResult; return Promise.resolve(permissionResult);
    }};
    Object.defineProperty(navigator, 'standalone', { value: standalone });
    Object.defineProperty(navigator, 'serviceWorker', { value: { register: async (url, settings) => {
      window.__events.push({ name: 'register', url, scope: settings.scope });
      return { active: {}, pushManager: { getSubscription: async () => window.__localSubscription,
        subscribe: async () => { window.__events.push('subscribe'); window.__localSubscription = subscription(); return window.__localSubscription; } } };
    }}});
    const realFetch = window.fetch;
    window.fetch = (url, init) => { window.__calls.push({ url, credentials: init.credentials, method: init.method, body: init.body, headers: init.headers }); window.__events.push('fetch:' + new URL(url).pathname); return realFetch(url, init); };
    Object.defineProperty(navigator, 'clipboard', { value: { writeText: async value => { window.__copied = value; } } });
    Object.defineProperty(navigator, 'share', { value: shareMode === 'cancel' ? async () => { throw new DOMException('Canceled', 'AbortError'); } : undefined });
  }, { standalone: options.standalone !== false, permissionResult: options.permissionResult || 'granted', shareMode: options.shareMode });
  const data = { subscription: null, topics: ['review', 'lecture'], liked: false, count: 0, testCount: 0, registered: !options.unknownSession };
  await context.route('https://api.infant83.io/**', async route => {
    const request = route.request(), url = new URL(request.url()), method = request.method();
    const headers = { 'access-control-allow-origin': origin, 'access-control-allow-credentials': 'true', 'access-control-allow-methods': 'GET,POST,PUT,DELETE,OPTIONS', 'access-control-allow-headers': 'content-type,accept', 'content-type': 'application/json' };
    if (method === 'OPTIONS') return route.fulfill({ status: 204, headers });
    let result = { ok: true }, status = 200;
    if (url.pathname === '/v1/metrics' || url.pathname === '/v1/metrics/events') result = metricsSummary(url.pathname.endsWith('/events') ? request.postDataJSON().articleId : url.searchParams.get('articleId'));
    else if (url.pathname === '/v1/config') result.vapidPublicKey = 'B' + 'A'.repeat(86);
    else if (url.pathname === '/v1/devices') { data.registered = true; result.deviceId = 'device-for-test'; }
    else if (url.pathname.endsWith('/like')) {
      if (method === 'PUT') { data.liked = request.postDataJSON().liked; data.count = data.liked ? 1 : 0; }
      result = { ok: true, count: data.count, liked: data.liked };
    } else if (url.pathname === '/v1/subscription/test') { data.testCount += 1; result.queued = true; }
    else if (url.pathname === '/v1/subscription') {
      if (!data.registered) { status = 401; result = { ok: false, error: 'missing_device' }; }
      else {
        if (method === 'PUT') { const body = request.postDataJSON(); data.subscription = body.subscription; data.topics = body.topics; }
        if (method === 'DELETE') data.subscription = null;
        result = { ok: true, subscribed: Boolean(data.subscription), subscription: data.subscription, topics: data.topics };
      }
    } else { status = 404; result = { ok: false, error: 'missing' }; }
    await route.fulfill({ status, headers, body: JSON.stringify(result) });
  });
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.goto(origin + '/AI_Tech_Review/reviews/2026-10-23_test/' + (options.english ? 'en/' : ''));
  await page.waitForFunction(() => window.__calls.some(call => call.url.endsWith('/v1/subscription')));
  return { page, context, data, errors };
}

browserTest('iPhone browser gives real installation instructions and never requests permission automatically', async () => {
  const { page, context, errors } = await setup({ ios: true, standalone: false });
  await page.getByRole('button', { name: '새 글 알림', exact: true }).first().click();
  await page.getByRole('heading', { name: 'ATRL을 홈 화면에 추가해 주세요' }).waitFor();
  assert.equal(await page.getByRole('button', { name: '새 글 알림 받기', exact: true }).count(), 0);
  assert.deepEqual(await page.evaluate(() => window.__events.filter(event => event.name === 'permission')), []);
  assert.deepEqual(errors, []);
  await context.close();
});

browserTest('subscribe follows a direct gesture; settings, test and unsubscribe work; resubscribe preserves granted permission', async () => {
  const { page, context, data, errors } = await setup({ ios: true, unknownSession: true });
  const opener = page.getByRole('button', { name: '새 글 알림', exact: true }).first();
  await opener.click();
  const subscribe = page.getByRole('button', { name: '새 글 알림 받기', exact: true });
  await subscribe.waitFor();
  await page.waitForFunction(() => !document.querySelector('[data-reader-action="subscribe"]').disabled);
  await subscribe.click();
  await page.getByRole('button', { name: '이 기기로 테스트 알림 보내기' }).waitFor();
  const events = await page.evaluate(() => window.__events);
  assert.equal(events.find(event => event.name === 'permission').active, true);
  assert.ok(events.findIndex(event => event.name === 'permission') < events.indexOf('fetch:/v1/devices'));
  await page.getByRole('checkbox', { name: '렉처 노트' }).uncheck();
  await page.getByRole('button', { name: '설정 저장' }).click();
  await page.getByText('알림 설정을 저장했어요.', { exact: true }).waitFor();
  assert.deepEqual(data.topics, ['review']);
  await page.getByRole('button', { name: '이 기기로 테스트 알림 보내기' }).click();
  await page.getByText(/테스트 알림 발송을 접수했어요/).waitFor();
  assert.equal(data.testCount, 1);
  await page.getByRole('button', { name: '이 기기에서 구독 해제' }).click();
  await page.getByText('이 기기의 새 글 알림을 해제했어요.', { exact: true }).waitFor();
  assert.equal(data.subscription, null);
  await page.getByRole('button', { name: '새 글 알림 받기', exact: true }).click();
  await page.getByRole('button', { name: '이 기기로 테스트 알림 보내기' }).waitFor();
  assert.equal(await page.evaluate(() => window.__events.filter(event => event.name === 'permission').length), 1);
  const calls = await page.evaluate(() => window.__calls);
  assert.equal(calls.filter(call => new URL(call.url).pathname === '/v1/devices').length, 1);
  assert.ok(calls.every(call => call.credentials === (new URL(call.url).pathname.startsWith('/v1/metrics') ? 'omit' : 'include')));
  assert.ok(calls.every(call => !Object.keys(call.headers).some(key => key.toLowerCase() === 'authorization')));
  await page.getByRole('button', { name: '닫기', exact: true }).click();
  assert.equal(await page.evaluate(() => document.activeElement.dataset.readerAction), 'open');
  assert.deepEqual(errors, []);
  await context.close();
});

browserTest('denied permission shows settings and never creates a subscription', async () => {
  const { page, context, data } = await setup({ ios: true, permissionResult: 'denied' });
  await page.getByRole('button', { name: '새 글 알림', exact: true }).first().click();
  await page.waitForFunction(() => !document.querySelector('[data-reader-action="subscribe"]').disabled);
  await page.getByRole('button', { name: '새 글 알림 받기', exact: true }).click();
  await page.getByText(/^알림이 꺼져 있어요\. iPhone 설정 → 알림/).waitFor();
  assert.equal(data.subscription, null);
  assert.equal(await page.evaluate(() => window.__calls.filter(call => call.url.endsWith('/v1/devices')).length), 0);
  await page.getByRole('button', { name: '다시 확인' }).click();
  assert.equal(await page.evaluate(() => window.__events.filter(event => event.name === 'permission').length), 1);
  await context.close();
});

browserTest('likes toggle from server response; share fallback keeps the English article path; cancel is silent', async () => {
  const { page, context, data } = await setup({ english: true });
  const top = page.locator('.atr-reader-actions-top');
  const bottom = page.getByRole('region', { name: 'Reader actions', exact: true });
  assert.equal(await page.getByRole('button', { name: 'Like', exact: true }).count(), 2);
  await top.getByRole('button', { name: 'Like', exact: true }).click();
  await page.waitForFunction(() => Array.from(document.querySelectorAll('[data-reader-action="like"]')).every(button => button.getAttribute('aria-pressed') === 'true' && button.getAttribute('aria-busy') === 'false'));
  assert.equal(data.count, 1);
  await bottom.getByRole('button', { name: 'Unlike', exact: true }).click();
  await page.waitForFunction(() => Array.from(document.querySelectorAll('[data-reader-action="like"]')).every(button => button.getAttribute('aria-pressed') === 'false' && button.getAttribute('aria-busy') === 'false'));
  assert.equal(data.count, 0);
  assert.equal(await page.evaluate(() => window.__calls.filter(call => new URL(call.url).pathname === '/v1/devices').length), 0);
  assert.equal(await page.evaluate(() => window.__calls.filter(call => call.url.endsWith('/like') && call.method === 'PUT').length), 2);
  await bottom.getByRole('button', { name: 'Share', exact: true }).click();
  await bottom.getByText('Article link copied.', { exact: true }).waitFor();
  assert.equal(await page.evaluate(() => window.__copied), 'https://infant83.io/AI_Tech_Review/reviews/2026-10-23_test/en/');
  await context.close();
  const canceled = await setup({ english: true, shareMode: 'cancel' });
  await canceled.page.getByRole('region', { name: 'Reader actions', exact: true }).getByRole('button', { name: 'Share', exact: true }).click();
  assert.deepEqual(await canceled.page.locator('.atr-reader-status').allTextContents(), ['', '']);
  await canceled.context.close();
});

for (const width of [320, 390, 736, 1280]) browserTest(`dialog stays inside viewport, focus and controls work at ${width}px`, async () => {
  const { page, context } = await setup({ width, height: 736 });
  await page.getByRole('button', { name: '새 글 알림', exact: true }).first().click();
  const bounds = await page.locator('dialog').boundingBox();
  assert.ok(bounds.x >= 0 && bounds.x + bounds.width <= width + 1);
  assert.ok(bounds.y >= 0 && bounds.y + bounds.height <= 737);
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
  for (const button of await page.locator('dialog button').all()) {
    const box = await button.boundingBox();
    assert.ok(box.height >= 44, 'touch target must be at least 44px high');
  }
  await page.keyboard.press('Shift+Tab');
  assert.equal(await page.evaluate(() => document.querySelector('dialog').contains(document.activeElement)), true);
  await page.keyboard.press('Escape');
  assert.equal(await page.locator('dialog').evaluate(element => element.open), false);
  await context.close();
});

function workerHarness() {
  const handlers = {}, shown = [], opened = [];
  const self = { registration: { scope: 'https://infant83.io/AI_Tech_Review/', showNotification: async (title, options) => shown.push({ title, options }) },
    addEventListener: (name, handler) => { handlers[name] = handler; },
    clients: { matchAll: async () => [], openWindow: async url => opened.push(url) } };
  vm.runInNewContext(workerSource, { self, URL });
  return { self, handlers, shown, opened };
}
function frontendHarness(options = {}) {
  const calls = [], events = [], channels = [], storage = options.storage || new Map();
  let permission = 'default', subscribeCount = 0, unsubscribeCount = 0, resolvePermission;
  const subscriptionJSON = { endpoint: 'https://push.example/device', keys: { p256dh: 'public', auth: 'auth' } };
  const subscription = { endpoint: subscriptionJSON.endpoint, toJSON: () => subscriptionJSON, unsubscribe: async () => {
    unsubscribeCount++; if (options.browserRemovalFails) throw Error('browser removal failed'); return true;
  }};
  const config = { apiBase: options.apiBase || 'https://api.infant83.io', scope: '/AI_Tech_Review/', article: options.article || null };
  let document;
  class MiniNode {
    constructor(tag) { this.tagName = tag.toUpperCase(); this.dataset = {}; this.style = {}; this.children = []; this.attributes = {}; this.listeners = {}; this._text = ''; this.classList = { add: (...names) => { this.className = [this.className || '', ...names].join(' '); } }; }
    set textContent(value) { this._text = String(value); this.children = []; }
    get textContent() { return this._text + this.children.map(child => child.textContent).join(''); }
    get parentElement() { return this.parentNode && this.parentNode.tagName ? this.parentNode : null; }
    set innerHTML(_) { throw Error('HTML injection is forbidden in reader controls'); }
    appendChild(child) { child.parentNode = this; this.children.push(child); return child; }
    replaceChildren(...children) { this._text = ''; this.children = []; children.forEach(child => this.appendChild(child)); }
    setAttribute(name, value) { this.attributes[name] = String(value); }
    removeAttribute(name) { delete this.attributes[name]; }
    getAttribute(name) { return this.attributes[name] || null; }
    addEventListener(name, listener) { (this.listeners[name] ||= []).push(listener); }
    insertAdjacentElement(position, element) { (this.adjacent ||= []).push({ position, element }); }
    focus() { document.activeElement = this; }
    closest() { return this.tagName === 'BUTTON' && this.dataset.readerAction ? this : this.parentNode && this.parentNode.closest ? this.parentNode.closest() : null; }
    querySelectorAll(selector) {
      const all = [];
      function walk(element) { for (const child of element.children || []) { all.push(child); walk(child); } }
      walk(this);
      return all.filter(element => {
        if (!element.tagName) return false;
        if (selector === '[data-reader-action]') return Boolean(element.dataset.readerAction);
        if (selector === '[data-reader-topic]') return Boolean(element.dataset.readerTopic);
        if (selector === '[data-reader-guide]') return Boolean(element.dataset.readerGuide);
        if (selector === 'input[data-reader-topic]:checked') return element.tagName === 'INPUT' && element.dataset.readerTopic && element.checked;
        return selector.split(',').some(part => {
          const tag = part.match(/^([a-z][a-z0-9]*)/);
          return tag && element.tagName === tag[1].toUpperCase() && (!part.includes(':disabled') || !element.disabled);
        });
      });
    }
    querySelector(selector) { return this.querySelectorAll(selector)[0] || null; }
    getClientRects() {
      let ancestor = this.parentNode;
      while (ancestor) {
        if (ancestor.tagName === 'DETAILS' && !ancestor.open && !(this.tagName === 'SUMMARY' && this.parentNode === ancestor)) return [];
        ancestor = ancestor.parentNode;
      }
      return [{}];
    }
    showModal() { this.open = true; }
    close() { this.open = false; (this.listeners.close || []).forEach(listener => listener()); }
  }
  const main = new MiniNode('main'), articleElement = new MiniNode('article'), header = new MiniNode('header'), topbar = new MiniNode('span');
  const metricsSlot = options.metricsSlot ? new MiniNode('div') : null, legacyMetricsAnchor = options.legacyMetricsAnchor ? new MiniNode('div') : null;
  const headline = options.withHeadline || options.heroHeadline ? new MiniNode('h1') : null;
  if (headline) (options.heroHeadline ? header : articleElement).appendChild(headline);
  if (options.gridParent) main.appendChild(articleElement);
  document = { querySelector: selector => {
    if (selector.includes(',')) return options.article ? main : header; // CSS lists use document order, not selector order.
    return ({ 'main article': articleElement, 'article:not(.review-card)': articleElement, main, h1: options.heroHeadline ? headline : null,
      '.topbar-links': options.noHeader || options.headerOnly ? null : topbar,
      '[data-reader-site-metrics]': metricsSlot, '.hero .stats': legacyMetricsAnchor,
      'body > header': options.noHeader ? null : header, header: options.noHeader ? null : header })[selector] || null;
  }, getElementById: () => ({ tagName: 'SCRIPT', type: 'application/json', textContent: JSON.stringify(config) }),
  documentElement: { lang: options.english ? 'en' : 'ko', style: {} }, currentScript: null, body: new MiniNode('body'), title: 'Article',
  visibilityState: options.visibility || 'visible', hasFocus() { return this.focused !== false; }, focused: options.focused !== false,
  createElement: tag => new MiniNode(tag), createElementNS: (_namespace, tag) => new MiniNode(tag), createTextNode: value => ({ textContent: value }), contains: () => true };
  if (options.hubPage) document.body.className = 'hub-page';
  const context = { URL, Intl, Uint8Array, Array, Promise, JSON, String, Number, Boolean, Error, TextEncoder, TextDecoder, AbortController,
    location: { protocol: 'https:', origin: 'https://infant83.io', pathname: options.pathname || '/AI_Tech_Review/', hostname: 'infant83.io' }, document,
    navigator: { userAgent: options.userAgent || '', standalone: options.standalone !== false, serviceWorker: {} },
    Notification: { get permission() { return permission; }, requestPermission: () => {
      events.push('permission');
      if (options.permissionPending) return new Promise(resolve => { resolvePermission = resolve; });
      permission = 'granted'; return Promise.resolve('granted');
    } },
    PushManager: function () {}, isSecureContext: true,
    atob: value => Buffer.from(value, 'base64').toString('binary'),
    setTimeout: options.clock ? options.clock.setTimeout : (callback, delay) => { const timer = setTimeout(callback, delay); if (delay >= 60000) timer.unref(); return timer; },
    clearTimeout: options.clock ? options.clock.clearTimeout : clearTimeout,
    fetch: async (url, init) => {
      calls.push({ url, init }); events.push(new URL(url).pathname);
      if (new URL(url).pathname === '/AI_Tech_Review/reader-publications.json') {
        return options.catalogResponse ? options.catalogResponse(url, init, calls) : new Response('', { status: 404 });
      }
      const status = options.responseStatus ? options.responseStatus(url, init, calls) : 200;
      return { ok: status >= 200 && status < 300, status, json: async () => options.responseJSON ? options.responseJSON(url, init) : ({ ok: true, subscription: subscriptionJSON }) };
    }
  };
  context.navigator.clipboard = { writeText: async value => { context.copied = value; } };
  context.getComputedStyle = element => ({ display: (options.gridParent && element === main) || (options.headlineGrid && element === header) ? 'grid' : 'block' });
  if (options.metricsStorage) {
    context.localStorage = { getItem: key => { if (options.storageBlocked) throw Error('blocked'); return storage.get(key) || null; },
      setItem: (key, value) => { if (options.storageBlocked) throw Error('blocked'); storage.set(key, value); } };
    let uuid = 0;
    context.crypto = { randomUUID: () => '00000000-0000-4000-8000-' + String(++uuid).padStart(12, '0') };
  }
  context.navigator.globalPrivacyControl = options.gpc === true;
  context.navigator.doNotTrack = options.dnt || null;
  context.scrollY = 1780;
  context.scrollX = 0;
  if (options.useClockDate) context.Date = class extends Date { constructor(...args) { super(...(args.length ? args : [1760000000000 + options.clock.now()])); } static now() { return 1760000000000 + options.clock.now(); } };
  context.scrollTo = (x, y) => { context.restoredScroll = [x, y]; };
  context.self = context;
  context.top = options.iframe ? {} : context;
  if (options.messageChannel) context.MessageChannel = class {
    constructor() {
      this.port1 = { onmessage: null, onmessageerror: null, close() {}, start() {} };
      this.port2 = { postMessage: data => queueMicrotask(() => { if (this.port1.onmessage) this.port1.onmessage({ data }); }), close() {} };
      channels.push(this);
    }
  };
  if (options.unsupported) { delete context.PushManager; delete context.Notification; delete context.navigator.serviceWorker; }
  context.window = context;
  // Printing keeps the initializer/name, while indentation is not semantic.
  const initializer = source.lastIndexOf('mount();');
  assert.ok(initializer > 0, 'test harness must suppress automatic DOM mounting');
  const testSource = source.slice(0, initializer) + '\n  window.__readerTest = { state: state, subscribe: subscribeFromGesture, unsubscribe: unsubscribe, ensureDevice: ensureDevice, mount: mount, open: openDialog, close: closeDialog, like: like, share: share, copy: copyLink, loadLikes: loadLikes, updateButtons: updateButtons, prepare: prepare, render: renderDialog, deviceGuide: deviceGuide, offerInstall: offerInstall, installedApp: installedApp, install: installFromGesture, refreshHistory: refreshNotificationState, refreshTitles: refreshNotificationTitles, foregroundNotifications: refreshForegroundNotifications, validateTitleCatalog: notificationTitleCatalog, acknowledgeArticle: typeof acknowledgeCurrentArticle === "function" ? acknowledgeCurrentArticle : null, markAllRead: markAllNotificationsRead, sanitizeHistory: notificationList, notificationHint: notificationHint, action: handleAction, startMetrics: startMetrics, refreshMetrics: refreshMetrics, recordMetrics: recordMetrics, applyMetrics: applyMetrics, metricsRoot: function () { return metricsRoot; }, metricsVisitor: metricsVisitorId, metricsPageShow: metricsPageShow, resumeMetrics: resumeMetrics, scheduleMetrics: scheduleMetrics };\n})();';
  vm.runInNewContext(testSource, context);
  const api = context.__readerTest;
  api.state.preparing = false;
  api.state.key = 'B' + 'A'.repeat(86);
  let current = options.existingSubscription ? subscription : null;
  api.state.registration = { active: options.notificationWorker, pushManager: { getSubscription: async () => current,
    subscribe: async () => { subscribeCount++; current = subscription; return subscription; } } };
  return { api, calls, events, channels, storage, subscription, subscriptionJSON, context, document, main, articleElement, topbar, header, headline, metricsSlot, legacyMetricsAnchor,
    releasePermission: value => { permission = value; if (resolvePermission) resolvePermission(value); },
    counts: () => ({ subscribeCount, unsubscribeCount }) };
}
function fakeClock() {
  let now = 0, next = 0;
  const timers = new Map();
  return {
    setTimeout: (callback, delay) => { const id = ++next; timers.set(id, { callback, at: now + delay }); return id; },
    clearTimeout: id => timers.delete(id),
    now: () => now,
    advance: milliseconds => {
      now += milliseconds;
      for (const [id, timer] of Array.from(timers.entries())) {
        if (timer.at <= now) { timers.delete(id); timer.callback(); }
      }
    }
  };
}
const flushPromises = () => new Promise(resolve => setImmediate(resolve));
const iphoneAgent = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_4 like Mac OS X) AppleWebKit/605.1.15 Version/18.4 Mobile/15E148 Safari/604.1';
const macChromeAgent = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/152.0.0.0 Safari/537.36';
const macSafariAgent = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/605.1.15 Version/26.0 Safari/605.1.15';
function modal(harness) { return harness.document.body.children.find(element => element.tagName === 'DIALOG'); }
function openModal(harness) { harness.api.mount(); harness.api.open(harness.topbar.children[0]); return modal(harness); }
function currentGuide(harness) { return modal(harness).querySelectorAll('details')[0]; }

test('iPhone browser shows three required installation steps and the real subscribe/test sequence without prompting', () => {
  const harness = frontendHarness({ userAgent: iphoneAgent, standalone: false });
  const dialog = openModal(harness);
  const guide = currentGuide(harness);
  assert.equal(harness.api.deviceGuide(), 'iphone');
  assert.equal(guide.open, true);
  assert.equal(guide.querySelectorAll('li').length, 3);
  assert.match(guide.textContent, /공유 메뉴/);
  assert.match(guide.textContent, /‘홈 화면에 추가’/);
  assert.match(guide.textContent, /이미 같은 주소의 웹앱 아이콘이 있으면/);
  assert.match(guide.textContent, /iOS ‘허용’/);
  assert.match(guide.textContent, /테스트 알림 보내기/);
  assert.equal(dialog.querySelectorAll('[data-reader-action]').some(element => element.dataset.readerAction === 'subscribe'), false);
  assert.equal(harness.events.filter(event => event === 'permission').length, 0);
});
test('installed iPhone web apps show subscription help without repeating installation instructions', async () => {
  const harness = frontendHarness({ userAgent: iphoneAgent });
  openModal(harness);
  assert.match(modal(harness).textContent, /홈 화면 앱으로 열었어요/);
  assert.doesNotMatch(currentGuide(harness).textContent, /‘홈 화면에 추가’/);
  await harness.context.Notification.requestPermission();
  harness.api.state.localSubscription = harness.subscription;
  harness.api.state.serverSubscription = harness.subscriptionJSON;
  harness.api.render();
  assert.match(currentGuide(harness).textContent, /이미 이 기기에서 새 글 알림/);
  assert.ok(currentGuide(harness).querySelectorAll('summary').length, 'subscribed readers can still discover the guide');
});
test('Mac Chrome and Safari default to matching optional-install and OS notification instructions', () => {
  for (const [agent, expected, menu, application] of [[macChromeAgent, 'mac-chrome', /전송, 저장 및 공유/, /Google Chrome/], [macSafariAgent, 'mac-safari', /파일 → Dock에 추가/, /Safari/]]) {
    const harness = frontendHarness({ userAgent: agent, standalone: false });
    const dialog = openModal(harness);
    assert.equal(harness.api.deviceGuide(), expected);
    assert.match(dialog.textContent, /일반 브라우저 탭에서도 알림/);
    assert.match(currentGuide(harness).textContent, menu);
    assert.match(currentGuide(harness).textContent, application);
    assert.match(currentGuide(harness).textContent, /이미 이 주소의 앱을 설치했다면 기존 Dock/);
    assert.match(currentGuide(harness).textContent, /날짜·시간/);
    assert.match(currentGuide(harness).textContent, /집중 모드/);
    assert.equal(dialog.querySelectorAll('[data-reader-action]').some(element => element.dataset.readerAction === 'install-app'), false);
    assert.equal(harness.events.length, 0);
  }
});
test('installed Mac apps do not ask the reader to install again', () => {
  const harness = frontendHarness({ userAgent: macChromeAgent });
  openModal(harness);
  assert.match(modal(harness).textContent, /설치한 웹앱으로 열었어요/);
  assert.doesNotMatch(currentGuide(harness).textContent, /전송, 저장 및 공유|이전 설치 여부/);
  assert.match(currentGuide(harness).textContent, /추가 macOS 권한/);
});
test('guide choice, disclosure state and select focus survive a full modal render', () => {
  const harness = frontendHarness({ userAgent: macChromeAgent, standalone: false });
  const dialog = openModal(harness);
  const previous = currentGuide(harness);
  previous.open = true;
  previous.listeners.toggle[0]();
  const select = previous.querySelectorAll('select')[0];
  select.value = 'iphone'; select.focus();
  dialog.listeners.change[0]({ target: select });
  assert.equal(harness.api.state.guideDevice, 'iphone');
  assert.equal(currentGuide(harness).open, true);
  assert.equal(harness.document.activeElement.dataset.readerGuide, 'device');
  assert.equal(harness.document.activeElement.value, 'iphone');
  previous.open = false; previous.listeners.toggle[0]();
  assert.equal(harness.api.state.guideOpen, true, 'removed disclosure events must not overwrite the current state');
  harness.api.render();
  assert.equal(currentGuide(harness).querySelectorAll('select')[0].value, 'iphone');
  assert.equal(currentGuide(harness).open, true);
  currentGuide(harness).open = false; currentGuide(harness).listeners.toggle[0]();
  harness.api.render();
  assert.equal(currentGuide(harness).open, false);
});
test('focus trap includes the guide summary/select and skips hidden closed-details controls', () => {
  const harness = frontendHarness({ userAgent: macChromeAgent, standalone: false });
  const dialog = openModal(harness);
  const summary = currentGuide(harness).querySelectorAll('summary')[0];
  summary.focus();
  let prevented = false;
  dialog.listeners.keydown[0]({ key: 'Tab', shiftKey: false, preventDefault() { prevented = true; } });
  assert.equal(prevented, true);
  assert.equal(harness.document.activeElement.dataset.readerAction, 'close');
  currentGuide(harness).open = true;
  dialog.listeners.keydown[0]({ key: 'Tab', shiftKey: true, preventDefault() {} });
  assert.equal(harness.document.activeElement.dataset.readerGuide, 'device');
});
test('a disclosure opened just before an asynchronous render keeps its native open state', () => {
  const harness = frontendHarness({ userAgent: macChromeAgent, standalone: false });
  openModal(harness);
  currentGuide(harness).open = true; // The browser's queued toggle event has not fired yet.
  harness.api.render();
  assert.equal(currentGuide(harness).open, true);
});
test('a real install offer is optional and prompts only after the explicit install action', async () => {
  const harness = frontendHarness({ userAgent: macChromeAgent, standalone: false });
  openModal(harness);
  let prompts = 0, prevented = 0;
  const offer = { preventDefault() { prevented++; }, prompt() { prompts++; return Promise.resolve(); }, userChoice: Promise.resolve({ outcome: 'accepted' }) };
  harness.api.offerInstall(offer);
  assert.equal(prevented, 1);
  assert.equal(prompts, 0);
  assert.ok(currentGuide(harness).querySelectorAll('[data-reader-action]').some(element => element.dataset.readerAction === 'install-app'));
  await harness.api.install();
  await harness.api.install();
  assert.equal(prompts, 1);
  assert.equal(harness.events.filter(event => event === 'permission').length, 0);
  assert.match(harness.api.state.feedback, /알림 허용은 별도 단계/);
  harness.api.installedApp();
  harness.api.offerInstall(offer);
  await harness.api.install();
  assert.equal(prompts, 1, 'installed apps must not offer installation again');
});
test('English guide text uses the matching browser and preserves optional installation wording', () => {
  const harness = frontendHarness({ userAgent: macSafariAgent, standalone: false, english: true });
  openModal(harness);
  assert.match(modal(harness).textContent, /Installing an app is optional/);
  assert.match(currentGuide(harness).textContent, /File → Add to Dock/);
  assert.match(currentGuide(harness).textContent, /Notification Center/);
});
function historyRecord(id, extra = {}) {
  return { id, title: 'New article ' + id, url: 'https://infant83.io/AI_Tech_Review/reviews/' + id + '/', receivedAt: 1792893600000, ...extra };
}
function replyingWorker(records, count = 0) {
  const worker = { requests: 0, postMessage(message, ports) {
    worker.requests++;
    assert.equal(message.type, 'atr-reader-notification-state');
    ports[0].postMessage({ ok: true, count, notifications: records });
  }};
  return worker;
}
test('notification-center records show observed time without pretending it is received time', async () => {
  const record = { id: 'native-observed', title: 'Native alert', url: 'https://infant83.io/AI_Tech_Review/reviews/native-observed/', source: 'notification-center', observedAt: 1792893600000 };
  const h = frontendHarness({ messageChannel: true, notificationWorker: replyingWorker([record], 1) });
  openModal(h); await h.api.refreshHistory(true);
  assert.equal(h.api.state.notificationHistory.length, 1);
  assert.equal(Object.hasOwn(h.api.state.notificationHistory[0], 'receivedAt'), false);
  assert.match(modal(h).textContent, /알림센터에서 확인/);
  assert.equal(modal(h).querySelectorAll('time')[0].dateTime, new Date(record.observedAt).toISOString());
  const invalid = h.api.sanitizeHistory({ ok: true, count: 1, notifications: [{ ...record, observedAt: -1 }] });
  assert.equal(invalid.length, 0);
});

test('lecture article identity permits the full 180-character document ID and rejects overflow', async () => {
  for (const size of [180, 181]) {
    const messages = [], id = 'lecture:' + 'a'.repeat(size);
    const worker = { postMessage(message, ports) { messages.push(message); ports[0].postMessage({ ok: true, count: 0, notifications: [] }); } };
    const h = frontendHarness({ article: { id, path: '/AI_Tech_Review/lectures/long-notes/' }, pathname: '/AI_Tech_Review/lectures/long-notes/', messageChannel: true, notificationWorker: worker });
    await h.api.acknowledgeArticle();
    assert.equal(messages.length, size === 180 ? 1 : 0);
    if (messages.length) assert.equal(messages[0].articleId, id);
  }
});

test('opened articles acknowledge their own ID only in a focused top-level article view', async () => {
  const messages = [], worker = { postMessage(message, ports) {
    messages.push(message); ports[0].postMessage({ ok: true, count: 0, notifications: [] });
  }};
  for (const options of [
    {}, { article: { id: 'one', path: '/AI_Tech_Review/reviews/one/' } },
    { article: { id: 'one', path: '/AI_Tech_Review/reviews/one/' }, pathname: '/AI_Tech_Review/reviews/two/' },
    { article: { id: 'one', path: '/AI_Tech_Review/reviews/one/' }, pathname: '/AI_Tech_Review/reviews/one/', visibility: 'hidden' },
    { article: { id: 'one', path: '/AI_Tech_Review/reviews/one/' }, pathname: '/AI_Tech_Review/reviews/one/', focused: false },
    { article: { id: 'one', path: '/AI_Tech_Review/reviews/one/' }, pathname: '/AI_Tech_Review/reviews/one/', iframe: true },
  ]) {
    const h = frontendHarness({ ...options, messageChannel: true, notificationWorker: worker });
    assert.equal(typeof h.api.acknowledgeArticle, 'function');
    await h.api.acknowledgeArticle();
  }
  assert.equal(messages.length, 0, 'hub, settings, unrelated and inactive pages must not acknowledge');
  for (const pathname of ['/AI_Tech_Review/reviews/one/', '/AI_Tech_Review/reviews/one/en/index.html']) {
    const h = frontendHarness({ article: { id: 'one', path: '/AI_Tech_Review/reviews/one/' }, pathname, messageChannel: true, notificationWorker: worker });
    await h.api.acknowledgeArticle();
    assert.equal(messages.at(-1).type, 'atr-reader-article-read');
    assert.equal(messages.at(-1).articleId, 'one');
    assert.equal(messages.at(-1).url, 'https://infant83.io/AI_Tech_Review/reviews/one/');
    assert.equal(h.calls.length, 0, 'reading acknowledgements remain local to the worker');
  }
});

test('recent alert records are bounded, deduplicated and validate current-origin scoped URLs and received timestamps', () => {
  const harness = frontendHarness();
  const records = harness.api.sanitizeHistory({ ok: true, count: 3, notifications: [
    historyRecord('valid', { title: '<img src=x onerror=alert(1)>', url: '/AI_Tech_Review/reviews/valid/en/?x=1#part' }),
    historyRecord('valid', { title: 'Duplicate must not replace first' }),
    historyRecord('foreign', { url: 'https://evil.example/article' }),
    historyRecord('outside', { url: 'https://infant83.io/other/' }),
    historyRecord('prefix', { url: 'https://infant83.io/AI_Tech_Review-other/' }),
    historyRecord('script', { url: 'javascript:alert(1)' }),
    historyRecord('userinfo', { url: 'https://user:secret@infant83.io/AI_Tech_Review/' }),
    historyRecord('bad-time', { receivedAt: '2026-10-25' }),
    historyRecord('negative-time', { receivedAt: -1 }),
    historyRecord('object-title', { title: { toString: null } })
  ] });
  assert.equal(records.length, 1);
  assert.equal(records[0].title, '<img src=x onerror=alert(1)>');
  assert.equal(records[0].url, 'https://infant83.io/AI_Tech_Review/reviews/valid/en/?x=1#part');
  assert.equal(harness.api.sanitizeHistory({ ok: true, count: -1, notifications: [] }), null);
  assert.equal(harness.api.sanitizeHistory({ ok: true, count: 0, notifications: {} }), null);
  assert.equal(harness.api.sanitizeHistory({ ok: false, count: 0, notifications: [] }), null);
  assert.equal(harness.api.sanitizeHistory({ ok: true, count: 0, notifications: Array.from({ length: 30 }, (_, i) => historyRecord('a' + i)) }).length, 20);
});
test('recent alerts appear before help with received times, safe title text and at most twenty expandable records', async () => {
  const worker = replyingWorker(Array.from({ length: 25 }, (_, i) => historyRecord('r' + i, i === 0 ? { title: '<script>literal title</script>' } : {})));
  const harness = frontendHarness({ messageChannel: true, notificationWorker: worker });
  const dialog = openModal(harness);
  await harness.api.refreshHistory(false);
  const recent = dialog.querySelectorAll('section').find(element => element.className === 'atr-reader-recent');
  assert.ok(recent);
  assert.equal(recent.querySelectorAll('li').length, 5);
  assert.equal(recent.querySelectorAll('a')[0].textContent, '<script>literal title</script>');
  assert.match(recent.querySelectorAll('time')[0].textContent, /^받은 시각/);
  assert.equal(recent.querySelectorAll('time')[0].dateTime, new Date(1792893600000).toISOString());
  assert.ok(recent.parentNode.children.indexOf(recent) < recent.parentNode.children.indexOf(currentGuide(harness)));
  for (let i = 0; i < 3; i++) {
    const more = dialog.querySelectorAll('[data-reader-action]').find(element => element.dataset.readerAction === 'recent-more');
    more.focus(); harness.api.action({ target: more });
  }
  const expanded = dialog.querySelectorAll('section').find(element => element.className === 'atr-reader-recent');
  assert.equal(expanded.querySelectorAll('li').length, 20);
  assert.equal(harness.document.activeElement.id, 'atr-reader-recent-title');
  assert.equal(harness.api.state.notificationHistory.length, 20);
  assert.equal(harness.api.state.historyCount, 0);
});

test('read-all waits for durable confirmation, keeps history and subscription, and retains focus in both languages', async () => {
  for (const english of [false, true]) {
    const records = [historyRecord('kept-one'), historyRecord('kept-two')];
    let durableCount = 24, pendingPort, mutations = 0;
    const worker = { postMessage(message, ports) {
      if (message.type === 'atr-reader-notifications-read-all') { mutations++; pendingPort = ports[0]; }
      else ports[0].postMessage({ ok: true, count: durableCount, notifications: records });
    }};
    const h = frontendHarness({ english, messageChannel: true, notificationWorker: worker });
    const local = { endpoint: 'https://push.example/unchanged' }, server = { ...local };
    h.api.state.localSubscription = local; h.api.state.serverSubscription = server;
    const topics = h.api.state.topics;
    openModal(h); await h.api.refreshHistory(true);
    const findButton = () => modal(h).querySelectorAll('[data-reader-action]').find(e => e.dataset.readerAction === 'read-all');
    const button = findButton(); assert.equal(button.disabled, false);
    assert.equal(button.textContent, english ? 'Mark all as read' : '모두 읽음으로 표시');
    button.focus(); const waiting = h.api.markAllRead();
    assert.equal(h.api.markAllRead(), waiting, 'double activation shares the one local request');
    assert.equal(h.api.state.historyCount, 24, 'the UI must not clear optimistically');
    assert.equal(h.api.state.readAllBusy, true); assert.equal(findButton().disabled, true);
    assert.match(findButton().textContent, english ? /Marking as read/ : /읽음으로 표시 중/);
    durableCount = 0; pendingPort.postMessage({ ok: true, readAll: true, count: 0, notifications: records });
    await waiting; await flushPromises();
    assert.equal(h.api.state.historyCount, 0); assert.equal(h.api.state.readAllBusy, false);
    assert.equal(h.api.state.readAllError, false); assert.equal(findButton().disabled, true);
    assert.match(modal(h).textContent, english ? /marked as read/ : /모두 읽음으로 표시했어요/);
    assert.equal(h.document.activeElement.id, 'atr-reader-recent-title');
    assert.deepEqual(Array.from(h.api.state.notificationHistory, e => e.id), records.map(e => e.id));
    assert.equal(h.api.state.localSubscription, local); assert.equal(h.api.state.serverSubscription, server);
    assert.equal(h.api.state.topics, topics); assert.equal(mutations, 1);
    assert.equal(h.calls.some(call => new URL(call.url).origin === 'https://api.infant83.io'), false);
    await h.api.markAllRead(); assert.equal(mutations, 1, 'zero unread has no mutation');
  }
});

test('read-all failure and an old-worker timeout retain unread state and never accept a late success', async () => {
  for (const mode of ['refused', 'missing-ack', 'timeout']) {
    const clock = fakeClock(), records = [historyRecord('unread-kept')]; let late;
    const worker = { postMessage(message, ports) {
      if (message.type !== 'atr-reader-notifications-read-all') return ports[0].postMessage({ ok: true, count: 2, notifications: records });
      if (mode === 'timeout') return;
      ports[0].postMessage(mode === 'refused' ? { ok: false, error: 'state_unavailable' } : { ok: true, count: 0, notifications: [] });
    }};
    const h = frontendHarness({ clock, english: mode === 'timeout', messageChannel: true, notificationWorker: worker });
    openModal(h); await h.api.refreshHistory(true);
    const waiting = h.api.markAllRead();
    if (mode === 'timeout') { late = h.channels.at(-1).port1.onmessage; clock.advance(7000); }
    await waiting; await flushPromises();
    if (late) { late({ data: { ok: true, readAll: true, count: 0, notifications: [] } }); await flushPromises(); }
    assert.equal(h.api.state.historyCount, 2); assert.equal(h.api.state.notificationHistory[0].id, 'unread-kept');
    assert.equal(h.api.state.readAllBusy, false); assert.equal(h.api.state.readAllError, true);
    assert.match(modal(h).textContent, mode === 'timeout' ? /Could not confirm/ : /처리 여부를 확인하지 못했어요/);
    assert.equal(h.api.state.configError, false); assert.equal(h.api.state.registrationError, false);
  }
});

test('a history reply begun before read-all cannot overwrite it or a newer post-clear receipt', async () => {
  const records = [historyRecord('history-kept')]; let oldHistoryPort, clearPort, queries = 0;
  const worker = { postMessage(message, ports) {
    if (message.type === 'atr-reader-notifications-read-all') { clearPort = ports[0]; return; }
    if (++queries === 1) { oldHistoryPort = ports[0]; return; }
    ports[0].postMessage({ ok: true, count: 1, notifications: [historyRecord('after-clear'), ...records] });
  }};
  const h = frontendHarness({ messageChannel: true, notificationWorker: worker });
  h.api.state.historyReady = true; h.api.state.historyCount = 2; h.api.state.notificationHistory = records;
  openModal(h);
  const waiting = h.api.markAllRead();
  clearPort.postMessage({ ok: true, readAll: true, count: 0, notifications: records });
  await waiting;
  oldHistoryPort.postMessage({ ok: true, count: 99, notifications: [historyRecord('stale')] });
  await flushPromises(); await flushPromises();
  assert.equal(h.api.state.historyCount, 1);
  assert.deepEqual(Array.from(h.api.state.notificationHistory, e => e.id), ['after-clear', 'history-kept']);
});

test('read-all sends no mutation from a hidden, unfocused or framed document', async () => {
  for (const options of [{ visibility: 'hidden' }, { focused: false }, { iframe: true }]) {
    let requests = 0;
    const worker = { postMessage() { requests++; } };
    const h = frontendHarness({ ...options, messageChannel: true, notificationWorker: worker });
    h.api.state.historyReady = true; h.api.state.historyCount = 2;
    await h.api.markAllRead();
    assert.equal(requests, 0); assert.equal(h.api.state.historyCount, 2);
  }
});

test('recent PDF lecture links open the site reader without changing stored identity or web lecture links', async () => {
  const pdf='https://infant83.io/AI_Tech_Review/archive/files/2026-notes.pdf';
  const records=[historyRecord('lecture:2026-notes',{url:pdf}),
    historyRecord('lecture:other',{url:'https://infant83.io/AI_Tech_Review/lectures/quantum-learning/'}),
    historyRecord('lecture:mismatch',{url:pdf})];
  const harness=frontendHarness({messageChannel:true,notificationWorker:replyingWorker(records)});
  const dialog=openModal(harness);await harness.api.refreshHistory(false);
  const recent=dialog.querySelectorAll('section').find(e=>e.className==='atr-reader-recent');
  const links=recent.querySelectorAll('a');
  assert.equal(links[0].href,'https://infant83.io/AI_Tech_Review/lectures/reader/?id=2026-notes');
  assert.equal(links[1].href,records[1].url);assert.equal(links[2].href,pdf);
  assert.equal(harness.api.state.notificationHistory[0].url,pdf);
});
test('new subscribers receive an empty recent-alert list without fetching or inventing old publications', async () => {
  const worker = replyingWorker([]);
  const harness = frontendHarness({ messageChannel: true, notificationWorker: worker });
  openModal(harness);
  await harness.api.refreshHistory(false);
  assert.match(modal(harness).textContent, /저장된 새 글 알림이 아직 없어요/);
  assert.match(modal(harness).textContent, /앞으로 도착하는 새 글 알림을 여기에/);
  assert.equal(harness.calls.length, 0);
  assert.equal(harness.api.state.notificationHistory.length, 0);
});
test('an old worker timeout preserves alert controls and a late response cannot overwrite a newer result', async () => {
  const clock = fakeClock();
  const oldWorker = { postMessage() {} };
  const harness = frontendHarness({ clock, messageChannel: true, notificationWorker: oldWorker });
  const waiting = harness.api.refreshHistory(true);
  const late = harness.channels[0].port1.onmessage;
  clock.advance(4000);
  await waiting;
  assert.equal(harness.api.state.historyReady, false);
  assert.equal(harness.api.state.configError, false);
  assert.equal(harness.api.state.registrationError, false);
  assert.equal(harness.api.state.busy, false);
  harness.api.state.registration.active = replyingWorker([historyRecord('new')]);
  await harness.api.refreshHistory(true);
  late({ data: { ok: true, count: 0, notifications: [historyRecord('old')] } });
  await flushPromises();
  assert.equal(harness.api.state.notificationHistory[0].id, 'new');
});
test('history requests are serialized across a controller change and stale worker data is ignored', async () => {
  let oldPort;
  const oldWorker = { requests: 0, postMessage(message, ports) { oldWorker.requests++; oldPort = ports[0]; } };
  const nextWorker = replyingWorker([historyRecord('current')]);
  const harness = frontendHarness({ messageChannel: true, notificationWorker: oldWorker });
  const initial = harness.api.refreshHistory(true);
  harness.context.navigator.serviceWorker.controller = nextWorker;
  harness.api.refreshHistory(true);
  assert.equal(nextWorker.requests, 0, 'the replacement request must wait for the earlier request to finish');
  oldPort.postMessage({ ok: true, count: 0, notifications: [historyRecord('stale')] });
  await initial;
  await flushPromises();
  assert.equal(oldWorker.requests, 1);
  assert.equal(nextWorker.requests, 1);
  assert.equal(harness.api.state.notificationHistory[0].id, 'current');
});
test('hidden, unfocused and framed documents do not send automatic notification confirmation requests', async () => {
  const worker = replyingWorker([historyRecord('visible')], 2);
  const harness = frontendHarness({ messageChannel: true, notificationWorker: worker, visibility: 'hidden' });
  await harness.api.refreshHistory(true);
  harness.document.visibilityState = 'visible'; harness.document.focused = false;
  await harness.api.refreshHistory(true);
  harness.document.focused = true; harness.context.top = {};
  await harness.api.refreshHistory(true);
  assert.equal(worker.requests, 0);
  harness.context.top = harness.context.self;
  await harness.api.refreshHistory(true);
  assert.equal(worker.requests, 1);
  assert.equal(harness.api.state.historyCount, 2, 'a worker may return a nonzero count while OS focus metadata catches up');
  assert.equal(harness.api.state.notificationHistory[0].id, 'visible');
});
test('only the current scoped worker hint refreshes history, and hidden hints wait until foreground', async () => {
  const worker = replyingWorker([historyRecord('hint')]);
  const harness = frontendHarness({ messageChannel: true, notificationWorker: worker, visibility: 'hidden' });
  harness.api.notificationHint({ data: { type: 'atr-reader-notifications-changed' }, source: { scriptURL: 'https://evil.example/sw.js' } });
  harness.api.notificationHint({ data: { type: 'atr-reader-notifications-changed' }, source: { scriptURL: 'https://infant83.io/AI_Tech_Review/sw.js' } });
  assert.equal(worker.requests, 0);
  harness.document.visibilityState = 'visible';
  await harness.api.refreshHistory(false);
  assert.equal(worker.requests, 1);
  harness.api.notificationHint({ data: { type: 'atr-reader-notifications-changed' }, source: { scriptURL: 'https://infant83.io/AI_Tech_Review/sw.js' } });
  await flushPromises();
  assert.equal(worker.requests, 2, 'a valid new-alert hint bypasses the debounce window');
  harness.api.notificationHint({ data: { type: 'atr-reader-notifications-changed' }, source: { scriptURL: 'https://infant83.io/elsewhere/sw.js' } });
  assert.equal(worker.requests, 2);
});
test('ordinary dialog re-renders never clear notification state or bypass request debounce', async () => {
  const worker = replyingWorker([historyRecord('kept')]);
  const harness = frontendHarness({ messageChannel: true, notificationWorker: worker });
  openModal(harness);
  await harness.api.refreshHistory(false);
  harness.api.render(); harness.api.render();
  await harness.api.refreshHistory(false);
  assert.equal(worker.requests, 1);
  assert.equal(harness.api.state.notificationHistory[0].id, 'kept');
});

function titlePublication(id, title = 'Current ' + id, extra = {}) {
  const lecture = id.startsWith('lecture:');
  return { id, title, topic: lecture ? 'lecture' : 'review', publishedAt: '2026-11-16',
    path: lecture ? '/AI_Tech_Review/archive/files/' + id.slice(8) + '.pdf' : '/AI_Tech_Review/reviews/' + id + '/', ...extra };
}
function titleFeed(articles) { return { revision: 'a'.repeat(40), articles }; }
function titleResponse(value, settings = {}) { return new Response(typeof value === 'string' ? value : JSON.stringify(value), { headers: { 'content-type': 'application/json', ...(settings.headers || {}) }, status: settings.status || 200 }); }
function recentLinks(h) { return modal(h).querySelectorAll('section').find(item => item.className === 'atr-reader-recent').querySelectorAll('a'); }
async function loadTitleHistory(h) { openModal(h); await h.api.refreshHistory(false); await h.api.refreshTitles(false); await flushPromises(); }

test('recent L008 uses current ID title text while receipt, links, count, times, order and expansion stay unchanged in KO and EN', async () => {
  const id = 'lecture:2026-11-16-classiq-qae-l008-notes-ko';
  const current = 'Classiq QAE L008: Classiq 양자 프로그램의 합성·실행·검증';
  for (const english of [false, true]) {
    const records = [historyRecord(id, { title: 'L008 old title', url: 'https://infant83.io/AI_Tech_Review/archive/files/' + id.slice(8) + '.pdf' }), historyRecord('older', { receivedAt: 1792807200000 })];
    const raw = JSON.stringify(records);
    const h = frontendHarness({ english, messageChannel: true, notificationWorker: replyingWorker(records, 2), catalogResponse: () => titleResponse(titleFeed([titlePublication(id, current)])) });
    await loadTitleHistory(h);
    assert.equal(recentLinks(h)[0].textContent, current);
    assert.equal(recentLinks(h)[0].href, 'https://infant83.io/AI_Tech_Review/lectures/reader/?id=' + id.slice(8) + (english ? '&lang=en' : ''));
    assert.equal(recentLinks(h)[1].textContent, records[1].title);
    assert.equal(h.api.state.historyCount, 2); assert.equal(h.api.state.historyLimit, 5);
    assert.equal(JSON.stringify(records), raw); assert.equal(JSON.stringify(h.api.state.notificationHistory), raw);
    assert.equal(modal(h).querySelectorAll('time')[0].dateTime, new Date(records[0].receivedAt).toISOString());
    const request = h.calls.find(call => call.url.endsWith('/reader-publications.json'));
    assert.equal(request.url, 'https://infant83.io/AI_Tech_Review/reader-publications.json');
    assert.equal(request.init.method, 'GET'); assert.equal(request.init.credentials, 'omit');
    assert.equal(request.init.redirect, 'error'); assert.equal(request.init.cache, 'no-store');
    assert.equal(request.init.body, undefined); assert.equal(h.calls.length, 1);
  }
});

test('reopening and foreground re-entry refetch current titles without ordinary-render requests or receipt changes', async () => {
  const record = historyRecord('renamed'); let title = 'First rename';
  const h = frontendHarness({ messageChannel: true, notificationWorker: replyingWorker([record], 1), catalogResponse: () => titleResponse(titleFeed([titlePublication(record.id, title)])) });
  await loadTitleHistory(h);
  h.api.render(); h.api.render(); assert.equal(h.calls.length, 1);
  h.api.close(); title = 'Second rename'; h.api.open(h.topbar.children[0]);
  await h.api.refreshTitles(false); await flushPromises();
  assert.equal(recentLinks(h)[0].textContent, title); assert.equal(h.calls.length, 2);
  title = 'Third rename'; h.api.foregroundNotifications(); await h.api.refreshTitles(false); await flushPromises();
  assert.equal(recentLinks(h)[0].textContent, title); assert.equal(h.calls.length, 3);
  assert.equal(h.api.state.notificationHistory[0].title, record.title); assert.equal(h.api.state.historyCount, 1);
});

test('catalog validation rejects complete malformed feeds rather than accepting foreign or mismatched entries', () => {
  const h = frontendHarness(), article = titlePublication('one');
  const invalid = [null, {}, { revision: 'bad', articles: [article] }, titleFeed([]),
    { ...titleFeed([article]), extra: true }, titleFeed([{ ...article, extra: true }]), titleFeed([article, { ...article }]),
    titleFeed([article, titlePublication('two', 'Other', { path: article.path })]),
    ...[
      { id: 'bad id' }, { id: 'a'.repeat(181) }, { title: '' }, { title: 'x'.repeat(241) }, { title: ' title ' }, { title: 'bad\nline' },
      { publishedAt: '2026-02-30' }, { topic: 'lecture' }, { path: '/AI_Tech_Review/reviews/two/' },
      { path: 'https://other.example/AI_Tech_Review/reviews/one/' }, { path: '/outside/reviews/one/' },
      { path: '/AI_Tech_Review/reviews/one/?token=x' }, { path: '/AI_Tech_Review/reviews/one/#part' },
      { path: '/AI_Tech_Review/reviews/%6fne/' }, { path: '/AI_Tech_Review/reviews/../one/' },
    ].map(change => titleFeed([{ ...article, ...change }]))];
  for (const value of invalid) assert.equal(h.api.validateTitleCatalog(value), null);
  const lecture = titlePublication('lecture:legacy-id', 'Lecture', { path: '/AI_Tech_Review/lectures/different-web-slug/' });
  assert.equal(h.api.validateTitleCatalog(titleFeed([lecture])).get(lecture.id), lecture.title);
  assert.equal(h.api.validateTitleCatalog(titleFeed([{ ...lecture, path: '/AI_Tech_Review/archive/files/other-id.pdf' }])), null);
  const fiveHundred = Array.from({ length: 500 }, (_, index) => titlePublication('id-' + index));
  assert.equal(h.api.validateTitleCatalog(titleFeed(fiveHundred)).size, 500);
  assert.equal(h.api.validateTitleCatalog(titleFeed([...fiveHundred, titlePublication('overflow')])), null);
});

test('missing ID, malformed, duplicate, offline, status and byte-limit failures retain the receipt title', async () => {
  const record = historyRecord('one'); const good = titleFeed([titlePublication('one', 'Updated')]);
  const valid = JSON.stringify(good), exact = valid + ' '.repeat(300000 - Buffer.byteLength(valid));
  const exactHarness = frontendHarness({ messageChannel: true, notificationWorker: replyingWorker([record]), catalogResponse: () => titleResponse(exact) });
  await loadTitleHistory(exactHarness); assert.equal(recentLinks(exactHarness)[0].textContent, 'Updated');
  for (const response of [
    () => titleResponse(titleFeed([titlePublication('another')])), () => titleResponse('{'),
    () => titleResponse(titleFeed([titlePublication('one'), titlePublication('one')])),
    () => Promise.reject(Error('offline')), () => titleResponse(good, { status: 503 }),
    () => titleResponse(exact + ' '), () => titleResponse('한'.repeat(100001)),
    () => titleResponse(good, { headers: { 'content-length': '300001' } }),
  ]) {
    const h = frontendHarness({ messageChannel: true, notificationWorker: replyingWorker([record], 3), catalogResponse: response });
    await loadTitleHistory(h);
    assert.equal(recentLinks(h)[0].textContent, record.title); assert.equal(h.api.state.historyCount, 3);
    assert.equal(h.api.state.notificationHistory.length, 1); assert.equal(h.api.state.notificationHistory[0].title, record.title);
    assert.equal(h.api.state.feedbackError, false);
  }
});

test('catalog failure after a successful rename restores the receipt fallback and malicious titles stay literal text', async () => {
  let good = true; const record = historyRecord('one'), title = '<img src=x onerror="bad()"> new title';
  const h = frontendHarness({ messageChannel: true, notificationWorker: replyingWorker([record]), catalogResponse: () => good ? titleResponse(titleFeed([titlePublication('one', title)])) : titleResponse('{') });
  await loadTitleHistory(h); assert.equal(recentLinks(h)[0].textContent, title); assert.equal(recentLinks(h)[0].children.length, 0);
  h.api.close(); good = false; h.api.open(h.topbar.children[0]); await h.api.refreshTitles(false); await flushPromises();
  assert.equal(recentLinks(h)[0].textContent, record.title);
});

test('a title-only response updates the existing recent link without replacing focus, section or scroll state', async () => {
  let release;
  const h = frontendHarness({ messageChannel: true, notificationWorker: replyingWorker([historyRecord('one')]), catalogResponse: () => new Promise(resolve => { release = resolve; }) });
  openModal(h); await h.api.refreshHistory(false); await flushPromises();
  const link = recentLinks(h)[0], section = link.parentNode.parentNode.parentNode;
  link.focus(); h.context.scrollY = 1234; h.api.state.historyLimit = 10;
  const waiting = h.api.refreshTitles(false); release(titleResponse(titleFeed([titlePublication('one', 'Current title')]))); await waiting;
  assert.equal(recentLinks(h)[0], link); assert.equal(h.document.activeElement, link);
  assert.equal(link.parentNode.parentNode.parentNode, section); assert.equal(link.textContent, 'Current title');
  assert.equal(h.context.scrollY, 1234); assert.equal(h.api.state.historyLimit, 10);
});

test('shared pending title fetches cannot delay history or let an obsolete reopen result overwrite the latest request', async () => {
  let first, second, calls = 0;
  const h = frontendHarness({ messageChannel: true, notificationWorker: replyingWorker([historyRecord('one')], 4), catalogResponse: () => new Promise(resolve => { if (++calls === 1) first = resolve; else second = resolve; }) });
  openModal(h); await h.api.refreshHistory(false); await flushPromises();
  assert.equal(h.api.state.historyReady, true); assert.equal(h.api.state.historyCount, 4);
  const shared = h.api.refreshTitles(false); assert.equal(h.api.refreshTitles(false), shared); assert.equal(calls, 1);
  h.api.close(); h.api.open(h.topbar.children[0]);
  first(titleResponse(titleFeed([titlePublication('one', 'Obsolete rename')])));
  await shared; await flushPromises();
  assert.equal(calls, 2); assert.equal(recentLinks(h)[0].textContent, 'New article one');
  second(titleResponse(titleFeed([titlePublication('one', 'Latest rename')])));
  await h.api.refreshTitles(false); assert.equal(recentLinks(h)[0].textContent, 'Latest rename');
});

test('catalog timeout falls back without blocking the separate SW history deadline and ignores late bytes', async () => {
  const clock = fakeClock(); let release;
  const h = frontendHarness({ clock, messageChannel: true, notificationWorker: replyingWorker([historyRecord('one')], 2), catalogResponse: () => new Promise(resolve => { release = resolve; }) });
  openModal(h); await h.api.refreshHistory(false); await flushPromises();
  assert.equal(h.api.state.historyReady, true); assert.equal(h.api.state.historyCount, 2);
  const waiting = h.api.refreshTitles(false); clock.advance(4000); await waiting;
  assert.equal(recentLinks(h)[0].textContent, 'New article one');
  release(titleResponse(titleFeed([titlePublication('one', 'Too late')]))); await flushPromises();
  assert.equal(recentLinks(h)[0].textContent, 'New article one'); assert.equal(h.api.state.busy, false);
});

test('ACK response rendering retains the title overlay and the existing local acknowledgement contract', async () => {
  const record = historyRecord('one'); const messages = [];
  const worker = { postMessage(message, ports) { messages.push(message); ports[0].postMessage({ ok: true, count: message.type === 'atr-reader-article-read' ? 0 : 1, notifications: [record] }); } };
  const h = frontendHarness({ article: { id: 'one', path: '/AI_Tech_Review/reviews/one/' }, pathname: '/AI_Tech_Review/reviews/one/', messageChannel: true, notificationWorker: worker, catalogResponse: () => titleResponse(titleFeed([titlePublication('one', 'Current one')])) });
  await loadTitleHistory(h); await h.api.acknowledgeArticle();
  assert.equal(recentLinks(h)[0].textContent, 'Current one'); assert.equal(h.api.state.historyCount, 0);
  assert.equal(h.api.state.notificationHistory[0].title, record.title);
  assert.equal(messages.at(-1).type, 'atr-reader-article-read'); assert.equal(messages.at(-1).articleId, record.id);
  assert.equal(messages.at(-1).url, record.url); assert.equal(h.calls.length, 1);
});

test('a pending permission request times out in 30 seconds and retries never duplicate the OS request', async () => {
  const clock = fakeClock();
  const harness = frontendHarness({ clock, permissionPending: true });
  const first = harness.api.subscribe();
  clock.advance(29999);
  await flushPromises();
  assert.equal(harness.api.state.busy, true);
  clock.advance(1);
  await first;
  assert.equal(harness.api.state.busy, false);
  assert.equal(harness.api.state.feedbackError, true);
  assert.match(harness.api.state.feedback, /권한 창이 응답하지 않았어요/);
  const retry = harness.api.subscribe();
  clock.advance(30000);
  await retry;
  assert.equal(harness.events.filter(event => event === 'permission').length, 1);
  harness.releasePermission('granted');
  await flushPromises();
  assert.equal(harness.calls.length, 0, 'a late permission result must not create a device or save a subscription');
  assert.equal(harness.api.state.serverSubscription, null);
  await harness.api.subscribe();
  assert.equal(harness.events.filter(event => event === 'permission').length, 1);
  assert.equal(harness.api.state.serverSubscription.endpoint, harness.subscription.endpoint);
});
test('a pending PushManager lookup times out in 25 seconds and retains one in-flight lookup', async () => {
  const clock = fakeClock();
  const harness = frontendHarness({ clock });
  let release, lookups = 0;
  const pending = new Promise(resolve => { release = resolve; });
  harness.api.state.registration.pushManager.getSubscription = () => { lookups++; return pending; };
  const first = harness.api.subscribe();
  await flushPromises();
  clock.advance(25000);
  await first;
  assert.equal(harness.api.state.busy, false);
  assert.match(harness.api.state.feedback, /알림 연결이 응답하지 않았어요/);
  const retry = harness.api.subscribe();
  await flushPromises();
  clock.advance(25000);
  await retry;
  assert.equal(lookups, 1);
  release(harness.subscription);
  await flushPromises();
  assert.equal(harness.api.state.localSubscription, null, 'a late lookup cannot report subscription success');
  assert.equal(harness.calls.filter(call => call.init.method === 'PUT').length, 0);
});
test('a pending PushManager subscribe times out without duplicates or a late server write', async () => {
  const clock = fakeClock();
  const harness = frontendHarness({ clock });
  let release, subscriptions = 0;
  const pending = new Promise(resolve => { release = resolve; });
  harness.api.state.registration.pushManager.subscribe = () => { subscriptions++; return pending; };
  const first = harness.api.subscribe();
  await flushPromises();
  clock.advance(25000);
  await first;
  assert.equal(harness.api.state.busy, false);
  const retry = harness.api.subscribe();
  await flushPromises();
  clock.advance(25000);
  await retry;
  assert.equal(subscriptions, 1);
  release(harness.subscription);
  await flushPromises();
  assert.equal(harness.api.state.serverSubscription, null);
  assert.equal(harness.calls.filter(call => call.init.method === 'PUT').length, 0);
  harness.api.state.registration.pushManager.getSubscription = async () => harness.subscription;
  await harness.api.subscribe();
  assert.equal(subscriptions, 1);
  assert.equal(harness.api.state.serverSubscription.endpoint, harness.subscription.endpoint);
});
test('a pending service worker registration restores preparation controls after 25 seconds', async () => {
  const clock = fakeClock();
  const harness = frontendHarness({ clock, responseJSON: url => url.endsWith('/v1/config')
    ? { ok: true, vapidPublicKey: 'B' + 'A'.repeat(86) } : { ok: true, subscription: null } });
  harness.context.navigator.serviceWorker.register = () => new Promise(() => {});
  const preparing = harness.api.prepare();
  await flushPromises();
  clock.advance(25000);
  await preparing;
  assert.equal(harness.api.state.preparing, false);
  assert.equal(harness.api.state.registrationError, true);
});
for (const notificationPermission of ['default', 'denied']) {
  test(`startup with ${notificationPermission} notification permission never queries native push subscriptions`, async () => {
    const harness = frontendHarness({ responseJSON: url => url.endsWith('/v1/config')
      ? { ok: true, vapidPublicKey: 'B' + 'A'.repeat(86) } : { ok: true, subscription: null } });
    harness.releasePermission(notificationPermission);
    const registration = harness.api.state.registration;
    registration.active = {};
    let lookups = 0;
    registration.pushManager.getSubscription = () => { lookups++; throw Error('unexpected native push lookup'); };
    harness.context.navigator.serviceWorker.register = async () => registration;
    await harness.api.prepare();
    assert.equal(lookups, 0);
    assert.equal(harness.api.state.preparing, false);
    assert.equal(harness.api.state.registrationError, false);
    assert.equal(harness.api.state.registration, registration);
    assert.equal(harness.api.state.localSubscription, null);
    assert.equal(harness.events.includes('permission'), false, 'startup must not request permission');
  });
}
test('startup with granted notification permission restores the existing native and server subscription state', async () => {
  const savedSubscription = { endpoint: 'https://push.example/device', keys: { p256dh: 'public', auth: 'auth' } };
  const harness = frontendHarness({ existingSubscription: true, responseJSON: url => url.endsWith('/v1/config')
    ? { ok: true, vapidPublicKey: 'B' + 'A'.repeat(86) } : { ok: true, subscription: savedSubscription } });
  harness.releasePermission('granted');
  harness.api.mount();
  const registration = harness.api.state.registration;
  registration.active = {};
  let lookups = 0;
  registration.pushManager.getSubscription = async () => { lookups++; return harness.subscription; };
  harness.context.navigator.serviceWorker.register = async () => registration;
  await harness.api.prepare();
  assert.equal(lookups, 1);
  assert.equal(harness.api.state.registrationError, false);
  assert.equal(harness.api.state.localSubscription, harness.subscription);
  assert.equal(harness.api.state.serverSubscription, savedSubscription);
  assert.equal(harness.topbar.children[0].textContent, '알림 설정');
  assert.equal(harness.events.includes('permission'), false, 'restoring permission must not prompt again');
});
test('an explicit subscription after default-permission startup queries push only after the permission gesture', async () => {
  const harness = frontendHarness({ responseJSON: (url, init) => url.endsWith('/v1/config')
    ? { ok: true, vapidPublicKey: 'B' + 'A'.repeat(86) }
    : { ok: true, subscription: init.method === 'PUT' ? JSON.parse(init.body).subscription : null } });
  const registration = harness.api.state.registration;
  registration.active = {};
  let lookups = 0;
  registration.pushManager.getSubscription = async () => { lookups++; harness.events.push('push-lookup'); return null; };
  harness.context.navigator.serviceWorker.register = async () => registration;
  await harness.api.prepare();
  assert.equal(lookups, 0);
  await harness.api.subscribe();
  assert.equal(lookups, 1);
  assert.equal(harness.events.filter(event => event === 'permission').length, 1);
  assert.ok(harness.events.indexOf('permission') < harness.events.indexOf('push-lookup'));
  assert.equal(harness.counts().subscribeCount, 1);
  assert.equal(harness.api.state.localSubscription, harness.subscription);
  assert.equal(harness.api.state.serverSubscription.endpoint, harness.subscription.endpoint);
  assert.equal(harness.calls.filter(call => call.init.method === 'PUT' && call.url.endsWith('/v1/subscription')).length, 1);
});
test('mount uses explicit header priority and inserts article controls immediately after the article', () => {
  const hub = frontendHarness();
  hub.api.mount();
  assert.equal(hub.topbar.children.length, 1);
  assert.equal(hub.topbar.children[0].dataset.readerAction, 'open');
  assert.equal(hub.header.children.length, 0);
  const article = frontendHarness({ article: { id: 'test-review', title: 'Review' } });
  article.api.mount();
  assert.equal(article.articleElement.adjacent[0].position, 'afterend');
  assert.equal(article.articleElement.adjacent[0].element.className, 'atr-reader-actions');
  assert.equal(article.main.children.length, 0);
  assert.equal(article.topbar.children.length, 1, 'long articles must also have a header alert button');
});
test('article header and footer alert buttons stay synchronized; layouts without a header keep footer only', async () => {
  const harness = frontendHarness({ article: { id: 'test-review', title: 'Review' } });
  harness.api.mount();
  const footerButton = harness.articleElement.adjacent[0].element.children.find(element => element.dataset && element.dataset.readerAction === 'open');
  const headerButton = harness.topbar.children[0];
  await harness.context.Notification.requestPermission();
  harness.api.state.localSubscription = harness.subscription;
  harness.api.state.serverSubscription = harness.subscriptionJSON;
  harness.api.updateButtons();
  assert.equal(headerButton.textContent, '알림 설정');
  assert.equal(footerButton.textContent, '알림 설정');
  for (const control of [headerButton, footerButton]) {
    assert.equal(control.getAttribute('aria-controls'), 'atr-reader-dialog');
    assert.equal(control.getAttribute('aria-haspopup'), 'dialog');
  }
  const noHeader = frontendHarness({ article: { id: 'test-review' }, noHeader: true });
  noHeader.api.mount();
  assert.equal(noHeader.topbar.children.length, 0);
  assert.equal(noHeader.header.children.length, 0);
  assert.ok(noHeader.articleElement.adjacent[0]);
  const plainHeader = frontendHarness({ article: { id: 'test-review' }, headerOnly: true });
  plainHeader.api.mount();
  assert.equal(plainHeader.header.children.length, 1);
});
test('article controls always include a direct copy button beside share and preserve the English URL', async () => {
  const harness = frontendHarness({ article: { id: 'test-review', title: 'Review' }, pathname: '/AI_Tech_Review/reviews/test-review/en/' });
  harness.api.mount();
  const controls = harness.articleElement.adjacent[0].element.children.filter(element => element.tagName === 'BUTTON');
  assert.deepEqual(controls.map(element => element.dataset.readerAction), ['like', 'share', 'copy', 'open']);
  await harness.api.copy();
  assert.equal(harness.context.copied, 'https://infant83.io/AI_Tech_Review/reviews/test-review/en/');
});
test('closing the modal restores original overflow, scroll position and opener focus', () => {
  const harness = frontendHarness();
  harness.api.mount();
  harness.document.body.style.overflow = 'auto';
  const opener = harness.topbar.children[0];
  harness.api.open(opener);
  assert.equal(harness.document.body.style.overflow, 'hidden');
  harness.api.close();
  assert.equal(harness.document.body.style.overflow, 'auto');
  assert.deepEqual(harness.context.restoredScroll, [0, 1780]);
  assert.equal(harness.document.activeElement, opener);
  assert.equal(opener.getAttribute('aria-expanded'), 'false');
});
test('likes and English sharing remain usable when web notifications are unsupported', async () => {
  const harness = frontendHarness({ article: { id: 'test-review', title: 'Review' }, unsupported: true,
    pathname: '/AI_Tech_Review/reviews/test-review/en/index.html',
    responseJSON: (url, init) => url.endsWith('/like') ? { ok: true, liked: JSON.parse(init.body).liked, count: 1 } : { ok: true } });
  await harness.api.like();
  assert.equal(harness.api.state.liked, true);
  assert.equal(harness.api.state.count, 1);
  await harness.api.share();
  assert.equal(harness.context.copied, 'https://infant83.io/AI_Tech_Review/reviews/test-review/en/');
});
test('rapid likes send only one mutation; retry remains idempotent after a failed response', async () => {
  let puts = 0;
  const harness = frontendHarness({ article: { id: 'test-review' }, responseStatus: (url, init) => {
    if (url.endsWith('/like') && init.method === 'PUT' && ++puts === 1) return 503;
    return 200;
  }, responseJSON: (url, init) => url.endsWith('/like') ? { ok: true, liked: JSON.parse(init.body).liked, count: 1 } : { ok: true } });
  await Promise.all([harness.api.like(), harness.api.like(), harness.api.like()]);
  assert.equal(puts, 1);
  assert.equal(harness.api.state.liked, false);
  await harness.api.like();
  const writes = harness.calls.filter(call => call.url.endsWith('/like'));
  assert.equal(writes.length, 2);
  assert.deepEqual(writes.map(call => JSON.parse(call.init.body).liked), [true, true]);
  assert.equal(harness.api.state.liked, true);
});
test('successful like loading clears its earlier retry error and rejects nonnumeric API counts', async () => {
  let gets = 0;
  const harness = frontendHarness({ article: { id: 'test-review' }, responseStatus: (url, init) => {
    if (url.endsWith('/like') && init.method === 'GET' && ++gets === 1) return 503;
    return 200;
  }, responseJSON: () => gets < 3 ? ({ ok: true, liked: false, count: '<img src=x onerror=alert(1)>', error: '<script>bad</script>' }) : ({ ok: true, liked: false, count: 4 }) });
  harness.api.mount();
  const status = harness.articleElement.adjacent[0].element.children.find(element => element.className === 'atr-reader-status');
  await harness.api.loadLikes();
  assert.match(status.textContent, /불러올 수 없어요/);
  await harness.api.loadLikes();
  assert.match(status.textContent, /불러올 수 없어요/);
  assert.equal(harness.api.state.count, null, 'invalid counts must not become a fake confirmed zero');
  await harness.api.loadLikes();
  assert.equal(status.textContent, '');
  assert.equal(harness.api.state.count, 4);
});
test('a slow initial like response cannot overwrite a newer confirmed mutation', async () => {
  let releaseRead;
  const harness = frontendHarness({ article: { id: 'test-review' }, responseJSON: (url, init) => {
    if (url.endsWith('/like') && init.method === 'GET') return new Promise(resolve => { releaseRead = resolve; });
    return url.endsWith('/like') ? { ok: true, liked: true, count: 1 } : { ok: true };
  }});
  harness.api.mount();
  const read = harness.api.loadLikes();
  await new Promise(resolve => setImmediate(resolve));
  await harness.api.like();
  releaseRead({ ok: true, liked: false, count: 0 });
  await read;
  assert.equal(harness.api.state.liked, true);
  assert.equal(harness.api.state.count, 1);
});
test('API storage failure keeps the existing push subscription for a safe retry', async () => {
  let puts = 0;
  const harness = frontendHarness({ responseStatus: (url, init) => {
    if (url.endsWith('/v1/subscription') && init.method === 'PUT' && ++puts === 1) return 503;
    return 200;
  }});
  await harness.api.subscribe();
  assert.equal(harness.api.state.localSubscription, harness.subscription);
  assert.equal(harness.api.state.serverSubscription, null);
  assert.equal(harness.api.state.feedbackError, true);
  await harness.api.subscribe();
  assert.equal(harness.counts().subscribeCount, 1);
  assert.equal(harness.events.filter(event => event === 'permission').length, 1);
  assert.equal(harness.api.state.feedbackError, false);
  assert.ok(harness.events.indexOf('permission') < harness.events.indexOf('/v1/devices'));
});
test('a missing device cookie never pretends to save a subscription', async () => {
  const harness = frontendHarness({ responseStatus: (url, init) => url.endsWith('/v1/subscription') && init.method === 'PUT' ? 401 : 200 });
  await harness.api.subscribe();
  assert.equal(harness.api.state.serverSubscription, null);
  assert.equal(harness.api.state.feedbackError, true);
  assert.match(harness.api.state.feedback, /쿠키/);
});
test('unsubscribe server failures retain retry state and do not claim complete success', async () => {
  for (const status of [401, 503]) {
    const harness = frontendHarness({ responseStatus: () => status });
    harness.api.state.localSubscription = harness.subscription;
    harness.api.state.serverSubscription = harness.subscriptionJSON;
    await harness.api.unsubscribe();
    assert.equal(harness.api.state.localSubscription, null);
    assert.equal(harness.api.state.pendingServerDelete, true);
    assert.equal(harness.api.state.feedbackError, true);
    assert.match(harness.api.state.feedback, /서버 연결을 지우지 못했어요/);
  }
});
test('unsubscribe browser failure does not claim complete success after server removal', async () => {
  const harness = frontendHarness({ browserRemovalFails: true });
  harness.api.state.localSubscription = harness.subscription;
  harness.api.state.serverSubscription = harness.subscriptionJSON;
  await harness.api.unsubscribe();
  assert.equal(harness.api.state.serverSubscription, null);
  assert.equal(harness.api.state.localSubscription, harness.subscription);
  assert.equal(harness.api.state.feedbackError, true);
});
test('embedded configuration cannot redirect credentialed requests to a foreign host', async () => {
  const harness = frontendHarness({ apiBase: 'https://evil.example/collect' });
  await harness.api.ensureDevice();
  assert.equal(harness.calls[0].url, 'https://api.infant83.io/v1/devices');
  assert.equal(harness.calls[0].init.credentials, 'include');
  assert.equal(Object.keys(harness.calls[0].init.headers).some(key => key.toLowerCase() === 'authorization'), false);
});
test('service worker allows only same-origin in-scope notification links and always displays invalid payloads', async () => {
  const { handlers, shown } = workerHarness();
  for (const url of ['https://evil.example/phish', 'https://infant83.io/other/', 'javascript:alert(1)', '/AI_Tech_Review/../outside/']) {
    let promise;
    handlers.push({ data: { json: () => ({ title: '<script>no execution</script>', url, icon: 'https://evil.example/x.png' }) }, waitUntil: p => { promise = p; } });
    await promise;
    assert.equal(shown.at(-1).options.data.url, 'https://infant83.io/AI_Tech_Review/');
    assert.equal(shown.at(-1).options.icon, 'https://infant83.io/AI_Tech_Review/assets/apple-touch-icon.png');
  }
  let promise;
  handlers.push({ data: { json: () => { throw Error('invalid JSON'); } }, waitUntil: p => { promise = p; } });
  await promise;
  assert.equal(shown.at(-1).title, 'Agentic Tech Review Letters');
  handlers.push({ data: { json: () => ({ title: { toString: null }, body: { toString: null }, articleId: { toString: null } }) }, waitUntil: p => { promise = p; } });
  await promise;
  assert.equal(shown.at(-1).title, 'Agentic Tech Review Letters');
  assert.match(shown.at(-1).options.body, /New article published/);
  assert.equal(Object.hasOwn(handlers, 'fetch'), false, 'must not rewrite or cache article requests');
});
function assertFreshNotificationTarget(actual, expected) {
  const fresh = new URL(actual), canonical = new URL(expected);
  const token = fresh.searchParams.get('_atr_refresh');
  assert.match(token, /^[a-z0-9]+-[a-z0-9]+$/);
  assert.notEqual(token, canonical.searchParams.get('_atr_refresh'));
  fresh.searchParams.delete('_atr_refresh'); canonical.searchParams.delete('_atr_refresh');
  assert.equal(fresh.href, canonical.href, 'real query parameters and anchors must survive');
  return token;
}
test('old PDF alerts with lecture identity open a reader with a return path, while no-ID legacy links stay unchanged',async()=>{
  const h=workerHarness(),pdf='https://infant83.io/AI_Tech_Review/archive/files/2026-notes.pdf';
  let pending;
  h.handlers.notificationclick({notification:{data:{url:pdf,articleId:'lecture:2026-notes'},close(){}},waitUntil:p=>{pending=p;}});
  await pending;
  assertFreshNotificationTarget(h.opened[0],'https://infant83.io/AI_Tech_Review/lectures/reader/?id=2026-notes');
  h.handlers.notificationclick({notification:{data:{url:pdf},close(){}},waitUntil:p=>{pending=p;}});
  await pending;assertFreshNotificationTarget(h.opened[1],pdf);
});
test('notification click opens a fresh article URL and navigates an existing exact match before focusing', async () => {
  const harness = workerHarness();
  const url = 'https://infant83.io/AI_Tech_Review/reviews/example/?view=full#section-2';
  let promise, closed = 0;
  harness.handlers.notificationclick({ notification: { data: { url }, close: () => closed++ }, waitUntil: p => { promise = p; } });
  await promise;
  assert.equal(closed, 1);
  assert.equal(harness.opened.length, 1);
  const firstToken = assertFreshNotificationTarget(harness.opened[0], url);
  const actions = [];
  harness.self.clients.matchAll = async () => [
    { type: 'window', url: 'https://infant83.io/AI_Tech_Review/', navigate: async () => { assert.fail('prefer exact article'); } },
    { type: 'window', url: url.replace('?view=full', '?view=full&_atr_refresh=old'), focus: async () => { assert.fail('do not focus stale DOM'); },
      navigate: async target => { actions.push(['navigate', target]); return { focus: async () => actions.push(['focus']) }; } }
  ];
  harness.handlers.notificationclick({ notification: { data: { url }, close() {} }, waitUntil: p => { promise = p; } });
  await promise;
  assert.deepEqual(actions.map(item => item[0]), ['navigate', 'focus']);
  assert.notEqual(assertFreshNotificationTarget(actions[0][1], url), firstToken);
  assert.equal(harness.opened.length, 1);
  harness.self.clients.matchAll = async () => { throw Error('clients unavailable'); };
  harness.handlers.notificationclick({ notification: { data: { url }, close() {} }, waitUntil: p => { promise = p; } });
  await promise;
  assert.equal(harness.opened.length, 2);
  assertFreshNotificationTarget(harness.opened[1], url);
});
test('notification click falls back from null, rejected or unavailable navigation without focusing stale pages', async () => {
  const url = 'https://infant83.io/AI_Tech_Review/reviews/example/';
  for (const failure of ['null', 'reject', 'unsupported', 'focus-reject']) {
    const harness = workerHarness();
    let staleFocus = 0, navigations = 0;
    const exact = { type: 'window', url, focus: async () => staleFocus++ };
    if (failure !== 'unsupported') exact.navigate = async target => {
      navigations++; assertFreshNotificationTarget(target, url);
      if (failure === 'reject') throw Error('closed');
      if (failure === 'focus-reject') return { focus: async () => { throw Error('focus unavailable'); } };
      return null;
    };
    harness.self.clients.matchAll = async () => [exact];
    let pending;
    harness.handlers.notificationclick({ notification: { data: { url }, close() {} }, waitUntil: p => { pending = p; } });
    await pending;
    assert.equal(staleFocus, 0, failure);
    assert.equal(navigations, failure === 'unsupported' ? 0 : 1);
    assert.equal(harness.opened.length, 1, failure);
    assertFreshNotificationTarget(harness.opened[0], url);
  }
});
test('notification click retries another scoped window after an exact client fails', async () => {
  const harness = workerHarness(), url = 'https://infant83.io/AI_Tech_Review/reviews/example/';
  const actions = [];
  harness.self.clients.matchAll = async () => [
    { type: 'window', url, navigate: async () => { actions.push('exact'); return null; } },
    { type: 'window', url: 'https://infant83.io/AI_Tech_Review/en/', navigate: async target => {
      actions.push('other'); assertFreshNotificationTarget(target, url); return { focus: async () => { actions.push('focus'); } };
    } }
  ];
  let pending;
  harness.handlers.notificationclick({ notification: { data: { url }, close() {} }, waitUntil: p => { pending = p; } });
  await pending;
  assert.deepEqual(actions, ['exact', 'other', 'focus']);
  assert.equal(harness.opened.length, 0);
});
test('notification click rejects foreign, out-of-scope and credentialed targets and clients', async () => {
  const harness = workerHarness(), safe = 'https://infant83.io/AI_Tech_Review/';
  harness.self.clients.matchAll = async () => [
    { type: 'window', url: 'https://foreign.example/AI_Tech_Review/', navigate: async () => assert.fail('foreign client') },
    { type: 'window', url: 'https://infant83.io/outside/', navigate: async () => assert.fail('outside client') },
    { type: 'window', url: 'https://user:pass@infant83.io/AI_Tech_Review/', navigate: async () => assert.fail('credentialed client') }
  ];
  for (const url of ['https://foreign.example/', 'https://infant83.io/outside/', 'https://user:pass@infant83.io/AI_Tech_Review/', 'javascript:alert(1)']) {
    let pending;
    harness.handlers.notificationclick({ notification: { data: { url }, close() {} }, waitUntil: p => { pending = p; } });
    await pending;
    assertFreshNotificationTarget(harness.opened.at(-1), safe);
  }
  assert.equal(harness.opened.length, 4);
  assert.equal(Object.hasOwn(harness.handlers, 'fetch'), false);
});

test('public metrics use browser storage separately from auth and do not create a reader session', async () => {
  const harness = frontendHarness({ metricsStorage: true, article: { id: 'test-review' }, responseJSON: () => metricsSummary('test-review') });
  harness.api.mount();
  harness.api.startMetrics();
  await flushPromises();
  assert.equal(harness.calls.length, 1);
  const call = harness.calls[0], body = JSON.parse(call.init.body);
  assert.equal(call.url, 'https://api.infant83.io/v1/metrics/events');
  assert.equal(call.init.credentials, 'omit');
  assert.deepEqual(Object.keys(body).sort(), ['articleId', 'eventId', 'type', 'visitorId']);
  assert.equal(body.type, 'open');
  assert.equal(body.articleId, 'test-review');
  assert.match(body.visitorId, /^[a-f0-9-]{36}$/);
  assert.notEqual(body.eventId, body.visitorId);
  assert.equal(harness.storage.size, 1);
  assert.equal(harness.calls.some(value => value.url.includes('/v1/devices')), false);
  assert.equal(harness.api.metricsRoot().dataset.state, 'ready');
  assert.match(harness.api.metricsRoot().textContent, /이 글 열람11/);
  assert.match(harness.api.metricsRoot().textContent, /공유·복사5/);
  assert.doesNotMatch(harness.api.metricsRoot().textContent, /방문 브라우저/);
  harness.api.startMetrics();
  await flushPromises();
  assert.equal(harness.calls.length, 1, 'focus/pageshow must not count the same page again');
});
test('hidden and framed documents do not count or create an anonymous browser identifier', async () => {
  for (const options of [{ visibility: 'hidden' }, { iframe: true }]) {
    const harness = frontendHarness({ ...options, metricsStorage: true });
    harness.api.mount(); harness.api.startMetrics();
    await flushPromises();
    assert.equal(harness.calls.length, 0);
    assert.equal(harness.storage.size, 0);
    assert.doesNotMatch(harness.api.metricsRoot().textContent, /이 브라우저에서는 집계용 식별자를/);
    if (!options.iframe) {
      harness.document.visibilityState = 'visible';
      harness.api.startMetrics(); await flushPromises();
      assert.equal(JSON.parse(harness.calls[0].init.body).type, 'open');
    }
  }
});
test('privacy preferences and blocked storage use public totals without tracking or authentication cookies', async () => {
  for (const options of [{ gpc: true }, { dnt: '1' }, { dnt: 'yes' }, { storageBlocked: true }]) {
    const harness = frontendHarness({ ...options, metricsStorage: true, responseJSON: () => metricsSummary() });
    harness.api.mount(); harness.api.startMetrics();
    await flushPromises();
    assert.equal(harness.calls.length, 1);
    assert.equal(harness.calls[0].init.method, 'GET');
    assert.equal(harness.calls[0].init.credentials, 'omit');
    assert.equal(harness.calls[0].init.body, undefined);
    assert.equal(harness.storage.size, 0);
    assert.equal(harness.api.metricsRoot().dataset.state, 'ready');
    assert.doesNotMatch(harness.api.metricsRoot().textContent, /이 브라우저는|이 브라우저에서는|개인정보 보호 설정/);
  }
});
test('a persisted anonymous browser identifier is reused across English and Korean pages', async () => {
  const storage = new Map([['atr-reader-metrics-visitor:/AI_Tech_Review/', '11111111-1111-4111-8111-111111111111']]);
  for (const english of [true, false]) {
    const harness = frontendHarness({ metricsStorage: true, storage, english, article: { id: 'same-review' } });
    harness.api.mount(); harness.api.startMetrics(); await flushPromises();
    const body = JSON.parse(harness.calls[0].init.body);
    assert.equal(body.visitorId, '11111111-1111-4111-8111-111111111111');
    assert.equal(body.articleId, 'same-review');
  }
});
test('successful native sharing and link copying count separately after completion; cancel and failure do not count', async () => {
  const harness = frontendHarness({ metricsStorage: true, article: { id: 'test-review' }, responseJSON: () => metricsSummary('test-review') });
  harness.api.mount();
  let releaseShare;
  harness.context.navigator.share = () => new Promise(resolve => { releaseShare = resolve; });
  const sharing = harness.api.share();
  await flushPromises();
  assert.equal(harness.calls.length, 0, 'opening the share sheet does not count');
  harness.document.visibilityState = 'hidden';
  releaseShare(); await sharing; await flushPromises();
  assert.equal(JSON.parse(harness.calls[0].init.body).type, 'share', 'a completed user share can resolve while the page is backgrounded');
  await harness.api.copy(); await flushPromises();
  assert.equal(JSON.parse(harness.calls[1].init.body).type, 'copy');
  assert.notEqual(JSON.parse(harness.calls[0].init.body).eventId, JSON.parse(harness.calls[1].init.body).eventId);
  harness.context.navigator.share = async () => { const error = new Error('canceled'); error.name = 'AbortError'; throw error; };
  await harness.api.share(); await flushPromises();
  assert.equal(harness.calls.length, 2);
  harness.context.navigator.share = async () => { throw Error('unavailable'); };
  await harness.api.share();
  harness.context.navigator.clipboard.writeText = async () => { throw Error('permission denied'); };
  await harness.api.copy(); await flushPromises();
  assert.equal(harness.calls.length, 2);
});
test('native sharing fallback records only a successful link copy', async () => {
  const harness = frontendHarness({ metricsStorage: true, article: { id: 'test-review' }, responseJSON: () => metricsSummary('test-review') });
  harness.api.mount(); await harness.api.share(); await flushPromises();
  assert.equal(harness.calls.length, 1);
  assert.equal(JSON.parse(harness.calls[0].init.body).type, 'copy');
});
test('analytics failures remain separate from successful sharing and never render fake zero counters', async () => {
  const harness = frontendHarness({ metricsStorage: true, article: { id: 'test-review' }, responseStatus: () => 503 });
  harness.api.mount(); await harness.api.copy(); await flushPromises();
  assert.match(harness.api.metricsRoot().textContent, /이 글 열람—/);
  assert.match(harness.articleElement.adjacent[0].element.textContent, /글 주소를 복사했어요/);
  assert.equal(harness.api.metricsRoot().dataset.state, 'error');
  assert.equal(harness.api.state.feedbackError, false);
});
test('public metrics validate every count, matching article and start date before displaying a result', () => {
  const harness = frontendHarness({ article: { id: 'test-review' } });
  harness.api.mount();
  const invalid = [
    { ...metricsSummary('test-review'), since: '<img src=x>' },
    { ...metricsSummary('test-review'), site: { ...metricsSummary().site, visitors: '99' } },
    { ...metricsSummary('test-review'), article: { id: 'other', opens: 3, shares: 1, copies: 1 } },
    { ...metricsSummary('test-review'), article: { id: 'test-review', opens: -1, shares: 1, copies: 1 } }
  ];
  for (const data of invalid) assert.throws(() => harness.api.applyMetrics(data), /invalid_metrics/);
  assert.match(harness.api.metricsRoot().textContent, /이 글 열람—/);
  harness.api.applyMetrics(metricsSummary('test-review'));
  assert.equal(harness.api.metricsRoot().querySelectorAll("details").length, 0);
  assert.equal(harness.api.metricsRoot().querySelectorAll("a").length, 0, "article controls do not add a formal statistics guide");
});
test('a late metrics read cannot overwrite counts from a newer completed share', async () => {
  let releaseRead;
  const harness = frontendHarness({ metricsStorage: true, article: { id: 'test-review' }, responseJSON: (url, init) => {
    if (init.method === 'GET') return new Promise(resolve => { releaseRead = resolve; });
    return { ...metricsSummary('test-review'), article: { id: 'test-review', opens: 11, shares: 4, copies: 2 } };
  }});
  harness.api.mount();
  const read = harness.api.refreshMetrics(); await flushPromises();
  harness.context.navigator.share = async () => {};
  await harness.api.share(); await flushPromises();
  releaseRead(metricsSummary('test-review')); await read;
  assert.match(harness.api.metricsRoot().textContent, /공유·복사6/);
});
test('English hub metrics keep compact labels with a reading insights link', () => {
  const harness = frontendHarness({ english: true });
  harness.api.mount(); harness.api.applyMetrics(metricsSummary());
  assert.match(harness.api.metricsRoot().textContent, /Visitor browsers42/);
  assert.match(harness.api.metricsRoot().textContent, /Shares · copies12/);
  assert.match(harness.api.metricsRoot().textContent, /Alert subscriptions3 devices/);
  assert.equal(harness.api.metricsRoot().querySelectorAll("details").length, 0);
  assert.equal(harness.api.metricsRoot().querySelectorAll("a")[0].href, "/AI_Tech_Review/en/insights/");
  assert.equal(harness.api.metricsRoot().querySelectorAll("a")[0].textContent, "Reading insights");
});
test('English hub paths mount public statistics in the dedicated footer slot with legacy fallback intact', () => {
  for (const pathname of ['/AI_Tech_Review/en/', '/AI_Tech_Review/en/index.html']) {
    const harness = frontendHarness({ english: true, pathname, hubPage: true, metricsSlot: true, legacyMetricsAnchor: true });
    harness.api.mount(); harness.api.applyMetrics(metricsSummary());
    assert.equal(harness.api.metricsRoot().parentNode, harness.metricsSlot);
    assert.match(harness.metricsSlot.textContent, /Visitor browsers42/);
    assert.equal(harness.legacyMetricsAnchor.adjacent, undefined, 'dedicated placement wins over the legacy hero anchor');
  }
  const legacy = frontendHarness({ legacyMetricsAnchor: true }); legacy.api.mount();
  assert.equal(legacy.legacyMetricsAnchor.adjacent[0].position, 'afterend');
  assert.equal(legacy.legacyMetricsAnchor.adjacent[0].element, legacy.api.metricsRoot());
  const methods = frontendHarness({ pathname: '/AI_Tech_Review/methods/', metricsSlot: true }); methods.api.mount();
  assert.equal(methods.api.metricsRoot(), null);
});
test('hub alert icon retains its accessible name, dialog handler and subscription state updates', async () => {
  for (const english of [false, true]) {
    const harness = frontendHarness({ english, pathname: '/AI_Tech_Review/' + (english ? 'en/' : ''), hubPage: true, metricsSlot: true });
    harness.api.mount(); const opener = harness.topbar.children[0];
    assert.equal(opener.children[0].tagName, 'SVG');
    assert.equal(opener.children[0].getAttribute('aria-hidden'), 'true');
    assert.equal(opener.children[0].getAttribute('focusable'), 'false');
    assert.equal(opener.textContent, '');
    assert.equal(opener.getAttribute('aria-label'), english ? 'Alerts' : '알림 설정');
    assert.equal(opener.getAttribute('title'), english ? 'Alerts' : '알림 설정');
    assert.equal(opener.dataset.subscribed, 'false');
    await harness.context.Notification.requestPermission();
    harness.api.state.localSubscription = harness.subscription; harness.api.state.serverSubscription = harness.subscriptionJSON;
    harness.api.updateButtons();
    assert.equal(harness.topbar.children[0], opener);
    assert.equal(opener.dataset.subscribed, 'true');
    assert.equal(opener.children.length, 1);
    assert.equal(opener.getAttribute('aria-controls'), 'atr-reader-dialog');
    assert.equal(opener.listeners.click.length, 1);
  }
  const plain = frontendHarness(); plain.api.mount();
  assert.equal(plain.topbar.children[0].textContent, '새 글 알림');
  assert.equal(plain.topbar.children[0].children.length, 0, 'unchanged pages keep their original visible label');
  const article = frontendHarness({ article: { id: 'same-article' }, hubPage: true }); article.api.mount();
  assert.equal(article.topbar.children[0].textContent, '새 글 알림');
});

test('a storage-blocked copy cannot invalidate an in-flight public counter read', async () => {
  let releaseRead;
  const harness = frontendHarness({ metricsStorage: true, storageBlocked: true, article: { id: 'test-review' },
    responseJSON: () => new Promise(resolve => { releaseRead = resolve; }) });
  harness.api.mount(); const read = harness.api.refreshMetrics(); await flushPromises();
  await harness.api.copy();
  releaseRead(metricsSummary('test-review')); await read;
  assert.equal(harness.calls.length, 1);
  assert.equal(harness.api.metricsRoot().dataset.state, 'ready');
});
test('a subscription-change refresh queues one fresh read behind an older in-flight counter request', async () => {
  let releaseRead;
  const harness = frontendHarness({ responseJSON: () => new Promise(resolve => { releaseRead = resolve; }) });
  harness.api.mount();
  const initial = harness.api.refreshMetrics(); await flushPromises();
  harness.api.refreshMetrics(true); harness.api.refreshMetrics(true);
  assert.equal(harness.calls.length, 1);
  releaseRead(metricsSummary()); await initial; await flushPromises();
  assert.equal(harness.calls.length, 2);
  releaseRead(metricsSummary()); await flushPromises();
  assert.equal(harness.calls.length, 2);
});

test('likes immediately change the heart and known count while saving, then reconcile the server total', async () => {
  let releaseWrite;
  const harness = frontendHarness({ article: { id: 'test-review' }, responseJSON: (url, init) => {
    if (url.endsWith('/v1/devices')) return { ok: true, deviceId: 'existing-test-device' };
    if (url.endsWith('/like')) return new Promise(resolve => { releaseWrite = resolve; });
    return { ok: true };
  }});
  harness.api.mount(); harness.api.state.count = 4;
  const saving = harness.api.like();
  const button = harness.articleElement.adjacent[0].element.children.find(element => element.dataset.readerAction === 'like');
  const status = harness.articleElement.adjacent[0].element.children.find(element => element.className === 'atr-reader-status');
  assert.equal(harness.api.state.liked, true);
  assert.equal(harness.api.state.count, 5);
  assert.equal(button.getAttribute('aria-pressed'), 'true');
  assert.equal(button.getAttribute('aria-busy'), 'true');
  assert.equal(button.disabled, true);
  assert.match(status.textContent, /저장 중/);
  await flushPromises();
  releaseWrite({ ok: true, liked: true, count: 9 }); await saving;
  assert.equal(harness.api.state.count, 9, 'server totals may include other readers');
  assert.equal(button.getAttribute('aria-busy'), 'false');
  assert.equal(button.disabled, false);
  assert.match(status.textContent, /반영했어요/);
});
test('an optimistic unlike rolls back on failure, retaining the same desired retry state', async () => {
  let writes = 0;
  const harness = frontendHarness({ article: { id: 'test-review' }, responseStatus: (url, init) => url.endsWith('/like') && init.method === 'PUT' && ++writes === 1 ? 503 : 200,
    responseJSON: (url, init) => url.endsWith('/like') ? { ok: true, liked: JSON.parse(init.body).liked, count: 3 } : { ok: true, deviceId: 'device' } });
  harness.api.mount(); harness.api.state.count = 4; harness.api.state.liked = true;
  const saving = harness.api.like();
  assert.equal(harness.api.state.liked, false); assert.equal(harness.api.state.count, 3);
  await saving;
  assert.equal(harness.api.state.liked, true); assert.equal(harness.api.state.count, 4);
  assert.equal(harness.api.state.likeRetryDesired, false);
  const status = harness.articleElement.adjacent[0].element.children.find(element => element.className === 'atr-reader-status');
  assert.match(status.textContent, /이전 상태로 되돌렸어요/);
  assert.equal(status.children.find(element => element.tagName === 'BUTTON').dataset.readerAction, 'retry-like');
  await harness.api.like(true);
  const requests = harness.calls.filter(call => call.url.endsWith('/like'));
  assert.deepEqual(requests.map(call => JSON.parse(call.init.body).liked), [false, false]);
  assert.equal(harness.api.state.liked, false);
});
test('unknown initial totals stay unknown during optimistic feedback and a stale initial read cannot replace intent', async () => {
  let releaseRead, releaseWrite;
  const harness = frontendHarness({ english: true, article: { id: 'test-review' }, responseJSON: (url, init) => {
    if (url.endsWith('/like')) return new Promise(resolve => { if (init.method === 'GET') releaseRead = resolve; else releaseWrite = resolve; });
    return { ok: true, deviceId: 'device' };
  }});
  harness.api.mount();
  const read = harness.api.loadLikes(); await flushPromises();
  const saving = harness.api.like();
  const button = harness.articleElement.adjacent[0].element.children.find(element => element.dataset.readerAction === 'like');
  const status = harness.articleElement.adjacent[0].element.children.find(element => element.className === 'atr-reader-status');
  assert.equal(harness.api.state.liked, true); assert.equal(harness.api.state.count, null);
  assert.match(button.textContent, /♥ Like —/); assert.equal(status.textContent, 'Saving…');
  releaseRead({ ok: true, liked: false, count: 10 }); await read;
  assert.equal(harness.api.state.liked, true); assert.equal(harness.api.state.count, null);
  await flushPromises(); releaseWrite({ ok: true, liked: true, count: 11 }); await saving;
  assert.equal(harness.api.state.count, 11);
});
test('a timed-out registration cannot issue a late like write after optimistic state rolls back', async () => {
  const clock = fakeClock(); let releaseDevice;
  const harness = frontendHarness({ clock, article: { id: 'test-review' }, responseJSON: url => url.endsWith('/v1/devices')
    ? new Promise(resolve => { releaseDevice = resolve; }) : { ok: true, liked: true, count: 1 } });
  harness.api.mount(); harness.api.state.count = 0;
  const saving = harness.api.like(); await flushPromises();
  clock.advance(12000); await saving;
  assert.equal(harness.api.state.liked, false); assert.equal(harness.api.state.count, 0);
  assert.equal(harness.api.state.likeBusy, false);
  releaseDevice({ ok: true, deviceId: 'device' }); await flushPromises();
  assert.equal(harness.calls.some(call => call.url.endsWith('/like')), false);
  await harness.api.like(true);
  assert.equal(harness.api.state.liked, true);
  assert.equal(harness.calls.filter(call => call.url.endsWith('/v1/devices')).length, 1);
});
test('a timed-out pending write is reused by the same desired retry and confirmed once', async () => {
  const clock = fakeClock(); let releaseWrite;
  const harness = frontendHarness({ clock, article: { id: 'test-review' }, responseJSON: url => url.endsWith('/like')
    ? new Promise(resolve => { releaseWrite = resolve; }) : { ok: true, deviceId: 'device' } });
  harness.api.mount(); harness.api.state.count = 2;
  const first = harness.api.like(); await flushPromises(); clock.advance(12000); await first;
  assert.equal(harness.api.state.liked, false); assert.equal(harness.api.state.count, 2);
  const retry = harness.api.like(true); await flushPromises();
  assert.equal(harness.calls.filter(call => call.url.endsWith('/like')).length, 1);
  releaseWrite({ ok: true, liked: true, count: 3 }); await retry;
  assert.equal(harness.api.state.liked, true); assert.equal(harness.api.state.count, 3);
});
test('malformed mutation acknowledgments never confirm an optimistic like or fabricated count', async () => {
  const invalid = [
    { ok: true, liked: false, count: 4 }, { ok: true, liked: 'true', count: 4 }, { ok: true, liked: true, count: '4' },
    { ok: true, liked: true, count: -1 }, { liked: true, count: 4 }, { ok: true, liked: true, count: 1.5 }
  ];
  for (const result of invalid) {
    const harness = frontendHarness({ article: { id: 'test-review' }, responseJSON: url => url.endsWith('/like') ? result : { ok: true, deviceId: 'device' } });
    harness.api.mount(); harness.api.state.count = 3;
    await harness.api.like();
    assert.equal(harness.api.state.liked, false); assert.equal(harness.api.state.count, 3);
    assert.equal(harness.api.state.likeRetryDesired, true);
    assert.equal(harness.api.state.likeBusy, false);
  }
});
test('device registration is single-flight, reused after proof, and invalidated after a credentialed 401', async () => {
  let releaseDevice, deviceCalls = 0, failLike = true;
  const harness = frontendHarness({ article: { id: 'test-review' }, responseStatus: (url, init) => url.endsWith('/like') && init.method === 'PUT' && failLike ? 401 : 200,
    responseJSON: url => url.endsWith('/v1/devices') ? (++deviceCalls === 1 ? new Promise(resolve => { releaseDevice = resolve; }) : { ok: true, deviceId: 'device' }) : { ok: true, liked: true, count: 1 } });
  harness.api.mount();
  const first = harness.api.ensureDevice(), second = harness.api.ensureDevice(); await flushPromises();
  assert.equal(first, second); assert.equal(harness.calls.filter(call => call.url.endsWith('/v1/devices')).length, 1);
  releaseDevice({ ok: true, deviceId: 'device' }); await first;
  await harness.api.ensureDevice();
  assert.equal(harness.calls.filter(call => call.url.endsWith('/v1/devices')).length, 1);
  await harness.api.like(); assert.equal(harness.api.state.liked, false);
  failLike = false; await harness.api.like(true);
  assert.equal(harness.calls.filter(call => call.url.endsWith('/v1/devices')).length, 2);
  assert.equal(harness.api.state.liked, true);
});
test('a successful existing-session subscription read avoids registration before a like', async () => {
  const harness = frontendHarness({ unsupported: true, article: { id: 'test-review' }, responseJSON: url => url.endsWith('/v1/subscription')
    ? { ok: true, subscribed: false, subscription: null, topics: [] }
    : url.endsWith('/like') ? { ok: true, liked: true, count: 1 } : { ok: true, vapidPublicKey: 'B' + 'A'.repeat(86) } });
  harness.api.mount(); await harness.api.prepare(); await harness.api.like();
  assert.equal(harness.calls.some(call => call.url.endsWith('/v1/devices')), false);
  assert.equal(harness.api.state.liked, true);
});
test('retry after an ambiguous write and a confirming read preserves the original desired value', async () => {
  let writes = 0;
  const harness = frontendHarness({ article: { id: 'test-review' }, responseStatus: (url, init) => url.endsWith('/like') && init.method === 'PUT' && ++writes === 1 ? 503 : 200,
    responseJSON: url => url.endsWith('/like') ? { ok: true, liked: true, count: 5 } : { ok: true, deviceId: 'device' } });
  harness.api.mount(); harness.api.state.count = 4;
  await harness.api.like();
  await harness.api.loadLikes();
  assert.equal(harness.api.state.liked, true); assert.equal(harness.api.state.count, 5);
  await harness.api.like(true);
  assert.deepEqual(harness.calls.filter(call => call.url.endsWith('/like') && call.init.method === 'PUT').map(call => JSON.parse(call.init.body).liked), [true, true]);
  assert.equal(harness.api.state.count, 5);
});

test('a malformed liked flag in an initial read leaves unknown state and exposes a safe retry', async () => {
  const harness = frontendHarness({ article: { id: 'test-review' }, responseJSON: () => ({ ok: true, liked: 'false', count: 8 }) });
  harness.api.mount(); await harness.api.loadLikes();
  assert.equal(harness.api.state.count, null);
  assert.equal(harness.api.state.liked, false);
  const status = harness.articleElement.adjacent[0].element.children.find(element => element.className === 'atr-reader-status');
  assert.equal(status.dataset.readerStatusAction, 'load-likes');
  assert.match(status.textContent, /불러올 수 없어요/);
});

test('privacy exclusions stay respected without adding a reader-facing explanation paragraph', async () => {
  for (const options of [{ gpc: true }, { dnt: '1' }, { storageBlocked: true }]) {
    const harness = frontendHarness({ ...options, metricsStorage: true, responseJSON: () => metricsSummary() });
    harness.api.mount(); harness.api.startMetrics(); await flushPromises();
    assert.equal(harness.calls[0].init.method, 'GET');
    assert.equal(harness.storage.size, 0);
    assert.doesNotMatch(harness.api.metricsRoot().textContent, /이 브라우저는|개인정보 보호 설정|집계 기준/);
  }
});
test('a visible BFcache restore refreshes public totals without counting a second open or creating another identifier', async () => {
  const harness = frontendHarness({ metricsStorage: true, responseJSON: () => metricsSummary() });
  harness.api.mount(); harness.api.startMetrics(); await flushPromises();
  const visitor = Array.from(harness.storage.values())[0];
  harness.api.metricsPageShow({ persisted: true }); await flushPromises();
  assert.deepEqual(harness.calls.map(call => call.init.method), ['POST', 'GET']);
  assert.equal(harness.calls[1].url, 'https://api.infant83.io/v1/metrics');
  assert.equal(harness.calls[1].init.credentials, 'omit');
  assert.equal(harness.calls[1].init.body, undefined);
  assert.equal(harness.storage.size, 1);
  assert.equal(Array.from(harness.storage.values())[0], visitor);
  harness.api.metricsPageShow({ persisted: false }); await flushPromises();
  assert.equal(harness.calls.length, 2);
});
test('a BFcache restore does not create an identifier and skips hidden or framed pages', async () => {
  const visible = frontendHarness({ metricsStorage: true, responseJSON: () => metricsSummary() });
  visible.api.mount(); visible.api.metricsPageShow({ persisted: true }); await flushPromises();
  assert.equal(visible.calls[0].init.method, 'GET'); assert.equal(visible.storage.size, 0);
  for (const options of [{ visibility: 'hidden' }, { iframe: true }]) {
    const harness = frontendHarness({ ...options, metricsStorage: true });
    harness.api.mount(); harness.api.metricsPageShow({ persisted: true }); await flushPromises();
    assert.equal(harness.calls.length, 0); assert.equal(harness.storage.size, 0);
  }
});
test('BFcache refresh waits for a pending metrics write and cannot replace its count with an earlier snapshot', async () => {
  let releaseWrite;
  const harness = frontendHarness({ metricsStorage: true, responseJSON: (url, init) => init.method === 'POST'
    ? new Promise(resolve => { releaseWrite = resolve; })
    : { ...metricsSummary(), site: { ...metricsSummary().site, visitors: 43 } } });
  harness.api.mount(); harness.api.startMetrics(); await flushPromises();
  harness.api.metricsPageShow({ persisted: true }); harness.api.metricsPageShow({ persisted: true });
  await flushPromises();
  assert.equal(harness.calls.length, 1, 'GET must wait for the in-flight open POST');
  releaseWrite(metricsSummary()); await flushPromises(); await flushPromises();
  assert.deepEqual(harness.calls.map(call => call.init.method), ['POST', 'GET']);
  assert.match(harness.api.metricsRoot().textContent, /방문 브라우저43/);
});


test('supplementary grid pages never mount counters or modify their main layout', async () => {
  for (const pathname of ['/AI_Tech_Review/methods/', '/AI_Tech_Review/lectures/', '/AI_Tech_Review/archive/', '/AI_Tech_Review/briefings/']) {
    const harness = frontendHarness({ pathname, metricsStorage: true });
    harness.api.mount(); harness.api.startMetrics(); await flushPromises();
    assert.equal(harness.api.metricsRoot(), null);
    assert.equal(harness.main.children.length, 0);
    assert.equal(harness.main.adjacent, undefined);
    assert.equal(harness.calls.length, 0);
    assert.equal(harness.storage.size, 0);
  }
});
test('the review hub keeps compact visitor labels while articles have only article counters', () => {
  for (const pathname of ['/AI_Tech_Review/', '/AI_Tech_Review/index.html']) {
    const hub = frontendHarness({ pathname }); hub.api.mount(); hub.api.applyMetrics(metricsSummary());
    assert.match(hub.api.metricsRoot().textContent, /방문 브라우저42/);
    assert.equal(hub.api.metricsRoot().querySelectorAll('details').length, 0);
  }
  const article = frontendHarness({ article: { id: 'example' }, pathname: '/AI_Tech_Review/reviews/example/' });
  article.api.mount(); article.api.applyMetrics(metricsSummary('example'));
  assert.match(article.api.metricsRoot().textContent, /이 글 열람11/);
  assert.doesNotMatch(article.api.metricsRoot().textContent, /방문 브라우저|집계 기준|통계 안내/);
});

test('compact top controls follow an existing headline and synchronize view counters without another request', () => {
  const harness = frontendHarness({ article: { id: 'example' }, withHeadline: true });
  harness.api.mount(); harness.api.applyMetrics(metricsSummary('example'));
  const top = harness.headline.adjacent[0];
  assert.equal(top.position, 'afterend');
  assert.match(top.element.className, /atr-reader-actions-top/);
  assert.match(top.element.textContent, /조회11/);
  assert.equal(top.element.children.filter(element => element.tagName === 'BUTTON').length, 2);
  assert.match(harness.api.metricsRoot().textContent, /이 글 열람11/);
  assert.equal(harness.calls.length, 0);
});
test('top and bottom like controls show the same optimistic state, then server confirmation with one mutation', async () => {
  let release;
  const harness = frontendHarness({ article: { id: 'example' }, responseJSON: url => url.endsWith('/like') ? new Promise(resolve => { release = resolve; }) : { ok: true, deviceId: 'device' } });
  harness.api.mount(); harness.api.state.count = 2;
  const bottom = harness.articleElement.adjacent.find(item => item.position === 'afterend').element;
  const top = harness.articleElement.adjacent.find(item => item.position === 'afterbegin').element;
  const topLike = top.children.find(element => element.dataset.readerAction === 'like');
  const bottomLike = bottom.children.find(element => element.dataset.readerAction === 'like');
  top.listeners.click[0]({ target: topLike });
  bottom.listeners.click[0]({ target: bottomLike });
  for (const element of [topLike, bottomLike]) {
    assert.equal(element.getAttribute('aria-pressed'), 'true'); assert.equal(element.getAttribute('aria-busy'), 'true');
    assert.match(element.textContent, /좋아요 3/); assert.equal(element.disabled, true);
  }
  assert.match(top.textContent, /저장 중/); assert.match(bottom.textContent, /저장 중/);
  await flushPromises();
  assert.equal(harness.calls.filter(call => call.url.endsWith('/like')).length, 1);
  release({ ok: true, liked: true, count: 5 }); await flushPromises(); await flushPromises();
  for (const element of [topLike, bottomLike]) { assert.match(element.textContent, /좋아요 5/); assert.equal(element.getAttribute('aria-busy'), 'false'); }
});
test('both article like controls roll back together and keep retry available after failure', async () => {
  const harness = frontendHarness({ article: { id: 'example' }, responseStatus: url => url.endsWith('/like') ? 503 : 200, responseJSON: () => ({ ok: true, deviceId: 'device' }) });
  harness.api.mount(); harness.api.state.count = 7;
  await harness.api.like();
  const actions = harness.articleElement.adjacent.map(item => item.element);
  for (const action of actions) {
    const like = action.children.find(element => element.dataset.readerAction === 'like');
    assert.equal(like.getAttribute('aria-pressed'), 'false'); assert.match(like.textContent, /좋아요 7/);
    assert.match(action.textContent, /이전 상태로 되돌렸어요/);
    assert.equal(action.querySelectorAll('[data-reader-action]').filter(element => element.dataset.readerAction === 'retry-like').length, 1);
  }
});

test('article controls preserve a two-column parent grid and use its separate hero headline', () => {
  const harness = frontendHarness({ article: { id: 'example' }, gridParent: true, heroHeadline: true });
  const before = harness.main.children.slice();
  harness.api.mount();
  assert.deepEqual(harness.main.children, before, 'no new grid child may displace the sidebar');
  assert.ok(harness.articleElement.children.some(element => element.className === 'atr-reader-actions'));
  assert.match(harness.headline.adjacent[0].element.className, /atr-reader-actions-top/);
});
test('a headline that is a direct grid item keeps its original grid siblings', () => {
  const harness = frontendHarness({ article: { id: 'example' }, heroHeadline: true, headlineGrid: true });
  const before = harness.header.children.slice();
  harness.api.mount();
  assert.equal(harness.headline.adjacent, undefined, 'the top row must not become another item in the title grid');
  assert.deepEqual(harness.header.children.slice(0, before.length), before);
  assert.match(harness.header.adjacent[0].element.className, /atr-reader-actions-top/);
});


test('visible summaries refresh every minute with GET only and pause while hidden or offline',async()=>{
  const clock=fakeClock(),h=frontendHarness({clock,useClockDate:true,metricsStorage:true,responseJSON:()=>metricsSummary()});
  h.api.mount();h.api.startMetrics();await flushPromises();
  assert.equal(h.calls.length,1);assert.equal(h.calls[0].init.method,'POST');
  clock.advance(59999);await flushPromises();assert.equal(h.calls.length,1);
  clock.advance(1);await flushPromises();await flushPromises();assert.equal(h.calls.length,2);assert.equal(h.calls[1].init.method,'GET');
  h.document.visibilityState='hidden';h.api.resumeMetrics();clock.advance(180000);await flushPromises();assert.equal(h.calls.length,2);
  h.document.visibilityState='visible';h.api.resumeMetrics();await flushPromises();assert.equal(h.calls.length,3);
  h.context.navigator.onLine=false;h.api.resumeMetrics();clock.advance(180000);await flushPromises();assert.equal(h.calls.length,3);
  h.context.navigator.onLine=true;h.api.resumeMetrics();await flushPromises();assert.equal(h.calls.length,4);
  assert.equal(h.calls.filter(c=>c.init.method==='POST').length,1);
});

test('automatic summary refresh failure preserves the last counts and backs off instead of inventing zero',async()=>{
  const clock=fakeClock();let fail=false;
  const h=frontendHarness({clock,useClockDate:true,metricsStorage:true,responseJSON:()=>{if(fail)throw Error('synthetic outage');return metricsSummary();}});
  h.api.mount();h.api.startMetrics();await flushPromises();assert.match(h.api.metricsRoot().textContent,/방문 브라우저42/);
  fail=true;clock.advance(60000);await flushPromises();await flushPromises();
  assert.equal(h.api.metricsRoot().dataset.state,'stale');assert.match(h.api.metricsRoot().textContent,/방문 브라우저42/);assert.match(h.api.metricsRoot().textContent,/갱신 지연/);
  const calls=h.calls.length;clock.advance(119999);await flushPromises();assert.equal(h.calls.length,calls);
  fail=false;clock.advance(1);await flushPromises();await flushPromises();assert.equal(h.api.metricsRoot().dataset.state,'ready');
});

test('explicit internal mode and recognized browser automation suppress new metrics and like writes while keeping totals readable',async()=>{
  for(const mode of ['internal','automation']) {
    const storage=new Map(mode==='internal' ? [['atr-metrics-excluded:/AI_Tech_Review/','1']] : []);
    const h=frontendHarness({storage,metricsStorage:true,article:{id:'test-review'},responseJSON:()=>metricsSummary('test-review')});
    if(mode==='automation')h.context.navigator.webdriver=true;
    h.api.mount();h.api.startMetrics();await flushPromises();await h.api.like();await h.api.recordMetrics('copy');
    assert.equal(h.calls.length,1);assert.equal(h.calls[0].init.method,'GET');assert.equal(h.calls[0].init.credentials,'omit');
    assert.equal(h.api.metricsRoot().dataset.state,'ready');assert.ok(h.articleElement.adjacent[0].element.querySelectorAll('button').some(b=>b.dataset.readerAction==='like' && b.disabled));
  }
});
