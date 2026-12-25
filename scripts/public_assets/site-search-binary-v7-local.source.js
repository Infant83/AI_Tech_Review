/* Exact LZMA-alone binary packet; unchanged v3 records and Worker5/byte5. */
(function (root) {
  "use strict";
  const maximum = 2097152, fail = () => { throw Error("Invalid search transport"); };
  const hash = async bytes => [...new Uint8Array(await root.crypto.subtle.digest("SHA-256", bytes))].map(n => n.toString(16).padStart(2, "0")).join("");
  async function decodeAsync(input, options = {}) {
    await (options.yieldTask || (() => new Promise(resolve => setTimeout(resolve, 0))))();
    if (!(input instanceof Uint8Array) && !(input instanceof ArrayBuffer)) fail();
    if (input.byteLength < 28 || input.byteLength > 8 * 1024 * 1024) fail();
    // Own one verified snapshot even if the caller supplied a mutable view.
    const packet = new Uint8Array(input instanceof ArrayBuffer ? new Uint8Array(input) : input);
    if (packet[0] !== 65 || packet[1] !== 84 || packet[2] !== 82 || packet[3] !== 76 || packet[4] !== 55 || packet[5] !== 10) fail();
    const headerLength = new DataView(packet.buffer).getUint32(6, true);
    if (headerLength < 1 || headerLength > 512 || 10 + headerLength > packet.length) fail();
    const header = packet.subarray(10, 10 + headerLength);
    if (header.some(byte => byte > 127)) fail();
    let wire, text;
    try { text = new TextDecoder("utf-8", {fatal: true}).decode(header); wire = JSON.parse(text); } catch (_) { fail(); }
    const keys = ["version", "encoding", "bytes", "sha256", "compressedBytes", "compressedSha256"];
    if (!wire || typeof wire !== "object" || Array.isArray(wire) || Object.keys(wire).length !== keys.length ||
        keys.some((key, index) => Object.keys(wire)[index] !== key) || JSON.stringify(wire) !== text ||
        wire.version !== 7 || wire.encoding !== "lzma-alone-binary" ||
        !Number.isSafeInteger(wire.bytes) || wire.bytes < 1 || wire.bytes > maximum ||
        !Number.isSafeInteger(wire.compressedBytes) || wire.compressedBytes < 18 || wire.compressedBytes > maximum ||
        [wire.sha256, wire.compressedSha256].some(value => typeof value !== "string" || !/^[a-f0-9]{64}$/.test(value)) ||
        packet.length !== 10 + headerLength + wire.compressedBytes) fail();
    const WorkerType = options.Worker || root.Worker;
    if (typeof WorkerType !== "function" || [options.workerVersion, options.decoderVersion].some(value => typeof value !== "string" || !/^[a-f0-9]{12}$/.test(value)) ||
        (options.timeoutMs !== undefined && (!Number.isSafeInteger(options.timeoutMs) || options.timeoutMs < 1 || options.timeoutMs > 15000)) || options.signal?.aborted) fail();
    const base = new URL(options.root || "./", root.location.href);
    if (base.origin !== root.location.origin) fail();
    const url = new URL("assets/site-search-lzma-worker-v7-local.js", base);
    url.searchParams.set("v", options.workerVersion);url.searchParams.set("decoder", options.decoderVersion);
    // Transfer only a copied compressed tail, never the packet prefix/header.
    const compressed = packet.slice(10 + headerLength);
    if (compressed[0] !== 0x5d || compressed[1] !== 0 || compressed[2] !== 0 || compressed[3] !== 0x10 || compressed[4] !== 0 || compressed[13] !== 0 ||
        compressed.subarray(9, 13).some(byte => byte !== 0) ||
        compressed[5] + compressed[6] * 256 + compressed[7] * 65536 + compressed[8] * 16777216 !== wire.bytes ||
        await hash(compressed) !== wire.compressedSha256) fail();
    const restored = await new Promise((resolve, reject) => {
      let worker, timer, settled = false;
      const abort = () => finish(true);
      const finish = (error, value) => {
        if (settled) return;
        settled = true;clearTimeout(timer);options.signal?.removeEventListener("abort", abort);
        if (worker) { worker.onmessage = null;worker.onerror = null;worker.onmessageerror = null;worker.terminate(); }
        if (error) reject(Error("Invalid search transport"));else resolve(value);
      };
      try {
        if (options.signal?.aborted) return finish(true);
        worker = new WorkerType(url.href);
        timer = setTimeout(() => finish(true), options.timeoutMs || 15000);
        options.signal?.addEventListener("abort", abort, {once: true});
        worker.onerror = worker.onmessageerror = () => finish(true);
        worker.onmessage = event => {
          const message = event.data;
          if (!message || typeof message !== "object" || Array.isArray(message) || Object.keys(message).length !== 2 ||
              !["ok", "bytes"].every(key => Object.hasOwn(message, key)) || message.ok !== true ||
              !(message.bytes instanceof ArrayBuffer) || message.bytes.byteLength !== wire.bytes) return finish(true);
          finish(false, message.bytes);
        };
        worker.postMessage({bytes: compressed.buffer, expectedBytes: wire.bytes, expectedSha256: wire.sha256,
          compressedSha256: wire.compressedSha256}, [compressed.buffer]);
      } catch (_) { finish(true); }
    });
    if (await hash(restored) !== wire.sha256 || options.signal?.aborted) fail();
    let data;
    try { data = JSON.parse(new TextDecoder("utf-8", {fatal: true}).decode(restored)); } catch (_) { fail(); }
    const codec = options.codec || root.SiteSearchWireV3;
    if (!codec || codec.version !== 3 || typeof codec.decodeAsync !== "function") fail();
    const result = await codec.decodeAsync(data);
    if (options.signal?.aborted) fail();
    return result;
  }
  const api = {version: 7, decodeAsync};
  if (typeof module === "object" && module.exports) module.exports = api;else root.SiteSearchBinaryV7 = api;
})(typeof globalThis !== "undefined" ? globalThis : this);
