/* One bounded byte-only decode per Worker; no UI fallback. */
"use strict";
const decoderVersion = new URL(self.location.href).searchParams.get("decoder");
if (!/^[a-f0-9]{12}$/.test(decoderVersion || "")) throw Error("decoder-version");
importScripts("site-search-lzma-byte-v7-local.js?v=" + decoderVersion);
self.onmessage = async event => {
  self.onmessage = null;
  const sha = async bytes => [...new Uint8Array(await crypto.subtle.digest("SHA-256", bytes))].map(n => n.toString(16).padStart(2, "0")).join("");
  try {
    const data = event.data, keys = ["bytes", "expectedBytes", "expectedSha256", "compressedSha256"];
    if (!data || typeof data !== "object" || Array.isArray(data) || Object.keys(data).length !== keys.length ||
        keys.some(key => !Object.hasOwn(data, key)) || !(data.bytes instanceof ArrayBuffer) ||
        data.bytes.byteLength < 18 || data.bytes.byteLength > 2097152 ||
        !Number.isSafeInteger(data.expectedBytes) || data.expectedBytes < 1 || data.expectedBytes > 2097152 ||
        [data.expectedSha256, data.compressedSha256].some(value => typeof value !== "string" || !/^[a-f0-9]{64}$/.test(value))) throw Error("shape");
    if (!self.BoundedLzmaBytes || self.BoundedLzmaBytes.version !== 1) throw Error("decoder");
    const input = new Uint8Array(data.bytes);
    self.BoundedLzmaBytes.preflight(input, data.expectedBytes);
    if (await sha(input) !== data.compressedSha256) throw Error("compressed-hash");
    const result = self.BoundedLzmaBytes.decodeBytes(input, data.expectedBytes);
    if (result.bytes.byteLength !== data.expectedBytes || await sha(result.bytes) !== data.expectedSha256) throw Error("raw-hash");
    self.postMessage({ok: true, bytes: result.bytes.buffer}, [result.bytes.buffer]);
  } catch (_) { self.postMessage({ok: false}); }
  finally { self.close(); }
};
