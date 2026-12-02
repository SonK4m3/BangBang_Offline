// Deterministic Sixcube parser benchmark (Node 24, no dependencies).
// Usage: node dev/bench_parser.mjs
// Prints JSON: per-scenario median/p95 wall time, frames/s, MB/s and a
// checksum so correctness is compared along with speed.

import {performance} from 'node:perf_hooks';

// Optional comparison target, e.g. BB_PARSER_MODULE=../.artifacts/sixcube-old.mjs
const parserModule = process.env.BB_PARSER_MODULE || '../www/html5/sixcube.js';
const {SixcubeStream, encodeFrame} = await import(new URL(parserModule, import.meta.url));

const HANDSHAKE = Uint8Array.from([0, 0]);

function payloadFor(index, size) {
  const bytes = new Uint8Array(size);
  for (let i = 0; i < size; i++) bytes[i] = (index + i) & 0xff;
  return bytes;
}

function buildStream({frames, payloadSize}) {
  const parts = [HANDSHAKE];
  let checksum = 0;
  for (let index = 0; index < frames; index++) {
    const frame = encodeFrame((index * 31) & 0xffff, payloadFor(index, payloadSize));
    parts.push(frame);
    checksum = (checksum + frame.length + ((index * 31) & 0xffff)) >>> 0;
  }
  let total = 0;
  for (const part of parts) total += part.length;
  const bytes = new Uint8Array(total);
  let offset = 0;
  for (const part of parts) { bytes.set(part, offset); offset += part.length; }
  return {bytes, expectedFrames: frames, checksum};
}

function feed({bytes, expectedFrames, checksum}, chunkSize) {
  let frames = 0;
  let seen = 0;
  const stream = new SixcubeStream(frame => {
    frames += 1;
    seen = (seen + frame.raw.length + frame.msgId) >>> 0;
  });
  let last = 0;
  for (let offset = 0; offset < bytes.length; offset += chunkSize) {
    last = Math.min(bytes.length, offset + chunkSize);
    stream.push(bytes.subarray(offset, last));
  }
  if (frames !== expectedFrames) throw new Error(`frame count ${frames} != ${expectedFrames}`);
  if (seen !== checksum) throw new Error(`checksum ${seen} != ${checksum}`);
  return {frames, bytes: bytes.length};
}

const scenarios = [
  {id: 'tiny-1-byte-chunks', frames: 8000, payloadSize: 8, chunkSize: 1},
  {id: 'many-64k-chunks', frames: 4000, payloadSize: 24, chunkSize: 64 * 1024},
  {id: 'large-frames-64k', frames: 1200, payloadSize: 4088, chunkSize: 64 * 1024},
  {id: 'partial-257-byte', frames: 2500, payloadSize: 200, chunkSize: 257},
];

const report = {
  generatedAt: new Date().toISOString(),
  node: process.version,
  scenarios: [],
};

for (const scenario of scenarios) {
  const data = buildStream(scenario);
  // Warm-up one pass, then measure five independent passes.
  feed(data, scenario.chunkSize);
  const times = [];
  let result = null;
  for (let run = 0; run < 5; run++) {
    const started = performance.now();
    result = feed(data, scenario.chunkSize);
    times.push(performance.now() - started);
  }
  times.sort((a, b) => a - b);
  const median = times[Math.floor(times.length / 2)];
  const p95 = times[Math.floor(times.length * 0.95)];
  const bytesMB = result.bytes / (1024 * 1024);
  report.scenarios.push({
    id: scenario.id,
    frames: result.frames,
    bytes: result.bytes,
    chunkSize: scenario.chunkSize,
    runs: times.map(value => Number(value.toFixed(3))),
    medianMs: Number(median.toFixed(3)),
    p95Ms: Number(p95.toFixed(3)),
    framesPerSecond: Math.round(result.frames / (median / 1000)),
    mbPerSecond: Number((bytesMB / (median / 1000)).toFixed(1)),
  });
}

console.log(JSON.stringify(report, null, 2));
