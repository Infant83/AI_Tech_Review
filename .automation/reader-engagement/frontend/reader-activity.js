/* Bounded public presence. A browser estimate, never a person/account roster. */
(function () {
  "use strict";
  if (window.ATRLTraffic) return;
  var scope = "/AI_Tech_Review/", api = "https://api.infant83.io";
  if (location.protocol !== "https:" && location.protocol !== "http:") return;
  if (location.pathname !== scope.slice(0, -1) && !location.pathname.startsWith(scope)) return;
  var excludeKey = "atr-metrics-excluded:" + scope;
  var visitorKey = "atr-reader-metrics-visitor:" + scope;
  var pulseKey = "atr-presence-pulse:" + scope;
  var interval = 60000, timer = null, pending = null, generation = 0, failures = 0, stopped = false;
  var root, value, status, control, settingStatus, lastSuccess = null, serverExcluded = false;
  var english = String(document.documentElement.lang || "ko").toLowerCase().startsWith("en");
  function word(ko, en) { return english ? en : ko; }
  function excluded() { try { return localStorage.getItem(excludeKey) === "1"; } catch (_) { return false; } }
  function permitted() {
    return location.origin === "https://infant83.io" && !excluded() && navigator.webdriver !== true && navigator.globalPrivacyControl !== true
      && !/^(1|yes)$/i.test(String(navigator.doNotTrack || window.doNotTrack || ""));
  }
  function foreground() {
    try { return !stopped && window.self === window.top && document.visibilityState === "visible"
      && document.prerendering !== true && navigator.onLine !== false; } catch (_) { return false; }
  }
  function visitorId() {
    if (!permitted()) return null;
    try {
      var id = localStorage.getItem(visitorKey), valid = /^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/i;
      if (!valid.test(id || "")) {
        if (!window.crypto || typeof crypto.randomUUID !== "function") return null;
        id = crypto.randomUUID(); localStorage.setItem(visitorKey, id);
      }
      return valid.test(id || "") && localStorage.getItem(visitorKey) === id ? id : null;
    } catch (_) { return null; }
  }
  function emit() { window.dispatchEvent(new Event("atr:traffic-change")); }
  function setExcluded(next) {
    if (typeof next !== "boolean") return false;
    try {
      if (next) localStorage.setItem(excludeKey, "1"); else localStorage.removeItem(excludeKey);
      if (excluded() !== next) throw Error("storage_unavailable");
      if (control) control.checked = next;
      if (settingStatus) settingStatus.textContent = next
        ? word("이 브라우저의 새 이용 기록을 제외합니다.", "New activity from this browser is excluded.")
        : word("이 브라우저의 일반 집계를 사용합니다.", "Standard counting is enabled for this browser.");
      emit(); return true;
    } catch (_) {
      if (control) control.checked = excluded();
      if (settingStatus) settingStatus.textContent = word("설정을 저장하지 못했습니다. 브라우저 저장 권한을 확인해 주세요.", "Could not save this setting. Check browser storage permissions.");
      return false;
    }
  }
  function node(tag, text) { var el = document.createElement(tag); if (text !== undefined) el.textContent = text; return el; }
  function mount() {
    var footer = document.querySelector("footer"); if (!footer) return;
    root = node("section"); root.className = "atr-live-activity"; root.setAttribute("aria-label", word("현재 활동", "Current activity"));
    var line = node("p"); line.appendChild(node("span", word("최근 3분 활동 브라우저 ", "Browsers active in the last 3 minutes ")));
    value = node("strong", "—"); value.dataset.activeBrowsers = "true"; line.appendChild(value);
    root.appendChild(line);
    status = node("p", word("확인 중…", "Checking…")); status.className = "atr-activity-status"; root.appendChild(status);
    var info = node("details"), summary = node("summary", word("집계·내 이용 설정", "Counting and my activity"));
    info.appendChild(summary);
    info.appendChild(node("p", word("같은 브라우저의 탭은 하나로 봅니다. 실제 사람 수나 정확한 동시 연결 수가 아니며, 화면이 보일 때 약 60초마다 확인합니다.", "Tabs in one browser count once. This estimates active browsers, not people or exact simultaneous connections, and checks about every 60 seconds while visible.")));
    var label = node("label"); control = node("input"); control.type = "checkbox"; control.checked = excluded();
    control.dataset.excludeTraffic = "true"; label.appendChild(control);
    label.appendChild(node("span", word(" 내 이용을 통계에서 제외", " Exclude my activity from statistics"))); info.appendChild(label);
    info.appendChild(node("p", word("이 브라우저의 새 방문·열람·접속 상태와 좋아요 기록을 제외합니다. 이전 기록은 유지하며 다른 브라우저·설치 앱에서는 각각 설정해야 합니다.", "Excludes new visits, opens, presence and likes from this browser. Existing records remain. Set this separately in other browsers and installed apps.")));
    settingStatus = node("p"); settingStatus.setAttribute("role", "status"); info.appendChild(settingStatus);
    control.addEventListener("change", function () { setExcluded(control.checked); }); root.appendChild(info); footer.appendChild(root);
  }
  function clear() { if (timer !== null) { clearTimeout(timer); timer = null; } }
  function suspend() { clear(); generation++; if (pending) pending.abort(); pending = null; }
  function schedule() {
    clear(); if (!foreground()) return;
    timer = setTimeout(function () { timer = null; void refresh(); }, Math.min(300000, interval * Math.pow(2, Math.min(failures, 3))));
  }
  function recentPulse() {
    try { var at = Number(localStorage.getItem(pulseKey)); return at > 0 && Date.now() >= at && Date.now() - at < 50000; } catch (_) { return false; }
  }
  function rememberPulse() { try { localStorage.setItem(pulseKey, String(Date.now())); } catch (_) { /* Server also deduplicates. */ } }
  function validResult(body) {
    return body && body.ok === true && body.windowSeconds === 180 && typeof body.limited === "boolean"
      && typeof body.generatedAt === "string" && /^\d{4}-\d{2}-\d{2}T/.test(body.generatedAt) && Number.isFinite(Date.parse(body.generatedAt))
      && (body.limited ? body.activeBrowsers === null : Number.isSafeInteger(body.activeBrowsers) && body.activeBrowsers >= 0 && body.activeBrowsers <= 1000);
  }
  async function readPresence(response) {
    var declared = response.headers && response.headers.get("Content-Length");
    if (declared && /^\d+$/.test(declared) && Number(declared) > 4096) throw Error("presence_too_large");
    if (response.body && typeof response.body.getReader === "function") {
      var reader = response.body.getReader(), chunks = [], size = 0;
      try {
        while (true) {
          var next = await reader.read(); if (next.done) break;
          size += next.value.byteLength; if (size > 4096) throw Error("presence_too_large"); chunks.push(next.value);
        }
        var bytes = new Uint8Array(size), offset = 0;
        chunks.forEach(function (chunk) { bytes.set(chunk, offset); offset += chunk.byteLength; });
        return JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(bytes));
      } catch (error) { try { await reader.cancel(); } catch (_) {} throw error; }
      finally { reader.releaseLock(); }
    }
    var raw = await response.text();
    if (new TextEncoder().encode(raw).byteLength > 4096) throw Error("presence_too_large");
    return JSON.parse(raw);
  }
  async function refresh() {
    if (!root || !foreground() || pending) return;
    clear(); var sequence = ++generation, controller = new AbortController(); pending = controller;
    var timeout = setTimeout(function () { controller.abort(); }, 8000);
    var id = visitorId(), writing = !!id && !serverExcluded && !recentPulse();
    try {
      var response = await fetch(api + "/v1/presence", { method: writing ? "POST" : "GET", credentials: "omit", mode: "cors", cache: "no-store",
        headers: writing ? { Accept: "application/json", "Content-Type": "application/json" } : { Accept: "application/json" },
        body: writing ? JSON.stringify({ visitorId: id }) : undefined, signal: controller.signal });
      if (!response.ok) throw Error("presence_unavailable");
      var result = await readPresence(response);
      if (writing && result && result.ok === true && result.excluded === true && result.activeBrowsers === null) {
        serverExcluded = true; writing = false;
        response = await fetch(api + "/v1/presence", { method: "GET", credentials: "omit", mode: "cors", cache: "no-store", headers: { Accept: "application/json" }, signal: controller.signal });
        if (!response.ok) throw Error("presence_unavailable"); result = await readPresence(response);
      }
      if (!validResult(result)) throw Error("invalid_presence");
      if (sequence !== generation || !foreground()) return;
      if (writing && !result.excluded && !result.limited) rememberPulse();
      failures = result.limited ? 3 : 0; lastSuccess = result.generatedAt;
      value.textContent = result.limited ? "—" : new Intl.NumberFormat(english ? "en-US" : "ko-KR").format(result.activeBrowsers);
      root.dataset.state = result.limited ? "limited" : "ready";
      status.textContent = result.limited ? word("집계 한도에 도달해 접속 상태를 잠시 표시하지 않습니다.", "Presence is temporarily unavailable because its collection limit was reached.")
        : word("확인 ", "Checked ") + new Date(lastSuccess).toLocaleTimeString(english ? "en-GB" : "ko-KR", { hour12: false });
    } catch (_) {
      if (sequence !== generation || !foreground()) return;
      failures++;
      root.dataset.state = "stale";
      status.textContent = lastSuccess ? word("갱신 지연 · 마지막 정상 확인 ", "Update delayed · last successful check ")
        + new Date(lastSuccess).toLocaleTimeString(english ? "en-GB" : "ko-KR", { hour12: false }) : word("접속 상태를 확인하지 못했습니다.", "Could not confirm current activity.");
    } finally {
      clearTimeout(timeout); if (sequence === generation) { pending = null; schedule(); }
    }
  }
  function resume() { if (!foreground()) { suspend(); return; } if (!pending && timer === null) void refresh(); }
  window.ATRLTraffic = Object.freeze({ excluded: excluded, permitted: permitted, visitorId: visitorId, setExcluded: setExcluded });
  document.addEventListener("visibilitychange", function () { if (foreground()) resume(); else suspend(); });
  window.addEventListener("offline", suspend); window.addEventListener("online", resume);
  window.addEventListener("pagehide", function () { stopped = true; suspend(); });
  window.addEventListener("pageshow", function () { stopped = false; resume(); });
  window.addEventListener("storage", function (event) { if (event.key === excludeKey || event.key === null) { if (control) control.checked = excluded(); emit(); } });
  window.addEventListener("atr:traffic-change", function () { suspend(); resume(); });
  mount(); resume();
})();
