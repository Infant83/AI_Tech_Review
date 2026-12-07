/* Lossless gzip transport. The unchanged v3 codec still validates all fields. */
(function (root) {
  "use strict";
  const maxBytes = 8 * 1024 * 1024;
  const fail = () => { throw Error("Invalid search transport"); };
  const hex = bytes => [...new Uint8Array(bytes)].map(n => n.toString(16).padStart(2, "0")).join("");
  const hash = async bytes => hex(await root.crypto.subtle.digest("SHA-256", bytes));
  async function decodeAsync(wire, options = {}) {
    await (options.yieldTask || (() => new Promise(resolve => setTimeout(resolve, 0))))();
    const keys = ["version", "encoding", "bytes", "sha256", "compressedBytes", "compressedSha256", "data"];
    if (!wire || typeof wire !== "object" || Array.isArray(wire) || Object.keys(wire).length !== keys.length ||
        keys.some(key => !Object.hasOwn(wire, key)) || wire.version !== 4 || wire.encoding !== "gzip-base64" ||
        !Number.isSafeInteger(wire.bytes) || wire.bytes < 1 || wire.bytes > maxBytes ||
        !Number.isSafeInteger(wire.compressedBytes) || wire.compressedBytes < 18 || wire.compressedBytes > maxBytes ||
        !/^[a-f0-9]{64}$/.test(wire.sha256) || !/^[a-f0-9]{64}$/.test(wire.compressedSha256) ||
        typeof wire.data !== "string" || wire.data.length !== 4 * Math.ceil(wire.compressedBytes / 3)) fail();
    let binary;
    try { binary = root.atob(wire.data); } catch (_) { fail(); }
    if (binary.length !== wire.compressedBytes || root.btoa(binary) !== wire.data) fail();
    const compressed = Uint8Array.from(binary, character => character.charCodeAt(0));
    if (await hash(compressed) !== wire.compressedSha256) fail();
    const WorkerType = options.Worker || root.Worker;
    if (typeof WorkerType !== "function" || !/^[a-f0-9]{12}$/.test(options.workerVersion || "")) fail();
    const base = new URL(options.root || "./", root.location.href);
    if (base.origin !== root.location.origin) fail();
    const url = new URL("assets/site-search-gzip-worker-v4.js", base);
    url.searchParams.set("v", options.workerVersion);
    const restored = await new Promise((resolve, reject) => {
      let worker, timer, settled = false;
      const finish = (error, value) => {
        if (settled) return;
        settled = true; clearTimeout(timer);
        if (worker) { worker.onmessage = null; worker.onerror = null; worker.onmessageerror = null; worker.terminate(); }
        if (error) reject(Error("Invalid search transport")); else resolve(value);
      };
      try {
        worker = new WorkerType(url.href);
        timer = setTimeout(() => finish(true), options.timeoutMs || 15000);
        worker.onerror = worker.onmessageerror = () => finish(true);
        worker.onmessage = event => {
          const message = event.data;
          if (!message || message.ok !== true || !(message.bytes instanceof ArrayBuffer) || message.bytes.byteLength !== wire.bytes) return finish(true);
          finish(false, message.bytes);
        };
        worker.postMessage({bytes: compressed.buffer, expectedBytes: wire.bytes, expectedSha256: wire.sha256}, [compressed.buffer]);
      } catch (_) { finish(true); }
    });
    if (await hash(restored) !== wire.sha256) fail();
    let data;
    try { data = JSON.parse(new TextDecoder("utf-8", {fatal: true}).decode(restored)); } catch (_) { fail(); }
    const codec = options.codec || root.SiteSearchWireV3;
    if (!codec || codec.version !== 3 || typeof codec.decodeAsync !== "function") fail();
    return codec.decodeAsync(data);
  }
  const api = {version: 4, decodeAsync};
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.SiteSearchGzipV4 = api;
})(typeof globalThis !== "undefined" ? globalThis : this);
