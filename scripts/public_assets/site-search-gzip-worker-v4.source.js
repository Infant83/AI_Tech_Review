/* One operation per Worker. Output counters bound retained bytes, not native heap. */
"use strict";
self.onmessage = async event => {
  self.onmessage = null;
  let writer, reader;
  try {
    const data = event.data, maximum = 8 * 1024 * 1024;
    if (!data || !(data.bytes instanceof ArrayBuffer) || data.bytes.byteLength < 18 || data.bytes.byteLength > maximum ||
        !Number.isSafeInteger(data.expectedBytes) || data.expectedBytes < 1 || data.expectedBytes > maximum ||
        typeof data.expectedSha256 !== "string" || !/^[a-f0-9]{64}$/.test(data.expectedSha256)) throw Error("shape");
    const input = new Uint8Array(data.bytes);
    if (input[0] !== 31 || input[1] !== 139 || input[2] !== 8) throw Error("gzip");
    const stream = new DecompressionStream("gzip");
    writer = stream.writable.getWriter(); reader = stream.readable.getReader();
    const output = new Uint8Array(data.expectedBytes); let size = 0;
    const receive = (async () => {
      while (true) {
        const chunk = await reader.read();
        if (chunk.done) break;
        if (!(chunk.value instanceof Uint8Array) || chunk.value.byteLength > output.byteLength - size) throw Error("size");
        output.set(chunk.value, size); size += chunk.value.byteLength;
      }
      if (size !== output.byteLength) throw Error("size");
    })();
    const send = (async () => {
      for (let offset = 0; offset < input.byteLength; offset += 512) await writer.write(input.subarray(offset, offset + 512));
      await writer.close();
    })();
    await Promise.all([receive, send]);
    const sha = [...new Uint8Array(await crypto.subtle.digest("SHA-256", output))].map(n => n.toString(16).padStart(2, "0")).join("");
    if (sha !== data.expectedSha256) throw Error("hash");
    self.postMessage({ok: true, bytes: output.buffer}, [output.buffer]);
  } catch (_) {
    await Promise.allSettled([writer ? writer.abort() : null, reader ? reader.cancel() : null]);
    self.postMessage({ok: false});
  } finally {
    if (writer) { try { writer.releaseLock(); } catch (_) {} }
    if (reader) { try { reader.releaseLock(); } catch (_) {} }
    self.close();
  }
};
