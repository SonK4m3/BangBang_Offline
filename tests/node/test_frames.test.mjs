// Characterization tests for www/html5/sixcube.js framing (Phase 3B.0).
// Node 24 imports the browser ES module via syntax detection; the module is
// platform-neutral (Uint8Array only) so no DOM/browser is required.
import test from 'node:test';
import assert from 'node:assert/strict';
import {SixcubeStream, encodeFrame, versionProbe} from '../../www/html5/sixcube.js';

function collect() {
  const frames = [];
  let handshakes = 0;
  const stream = new SixcubeStream(frame => frames.push(frame), () => { handshakes += 1; });
  return {stream, frames, handshakes: () => handshakes};
}

test('handshake then one frame', () => {
  const {stream, frames, handshakes} = collect();
  stream.push(Uint8Array.from([0, 0]));
  assert.equal(handshakes(), 1);
  const frame = encodeFrame(501, Uint8Array.from([1, 2, 3]));
  stream.push(frame);
  assert.equal(frames.length, 1);
  assert.equal(frames[0].msgId, 501);
  assert.deepEqual([...frames[0].payload], [1, 2, 3]);
  assert.equal(frames[0].raw.length, frame.length);
});

test('fragmented frame waits for the remaining bytes', () => {
  const {stream, frames} = collect();
  stream.push(Uint8Array.from([0, 0]));
  const frame = encodeFrame(123, Uint8Array.from([9, 9]));
  stream.push(frame.slice(0, 4));
  assert.equal(frames.length, 0);
  stream.push(frame.slice(4));
  assert.equal(frames.length, 1);
  assert.equal(frames[0].msgId, 123);
});

test('multiple frames in one chunk', () => {
  const {stream, frames} = collect();
  stream.push(Uint8Array.from([0, 0]));
  const a = encodeFrame(1, Uint8Array.from([1]));
  const b = encodeFrame(2, Uint8Array.from([2]));
  const combined = new Uint8Array(a.length + b.length);
  combined.set(a, 0);
  combined.set(b, a.length);
  stream.push(combined);
  assert.deepEqual(frames.map(frame => frame.msgId), [1, 2]);
});

test('many frames in one chunk keep order, payloads and raw headers', () => {
  const {stream, frames} = collect();
  stream.push(Uint8Array.from([0, 0]));
  const encoded = [];
  for (let index = 0; index < 256; index++) {
    encoded.push(encodeFrame(index, new Uint8Array([index & 0xff, (index + 1) & 0xff])));
  }
  const combined = new Uint8Array(encoded.reduce((size, frame) => size + frame.length, 0));
  let offset = 0;
  for (const frame of encoded) { combined.set(frame, offset); offset += frame.length; }
  stream.push(combined);
  assert.equal(frames.length, 256);
  for (let index = 0; index < 256; index++) {
    assert.equal(frames[index].msgId, index);
    assert.deepEqual([...frames[index].payload], [index & 0xff, (index + 1) & 0xff]);
    assert.equal(frames[index].raw.length, encoded[index].length);
    assert.equal(frames[index].raw[0] | (frames[index].raw[1] << 8), encoded[index].length);
  }
});

test('a frame split across three chunks completes once', () => {
  const {stream, frames} = collect();
  stream.push(Uint8Array.from([0, 0]));
  const frame = encodeFrame(321, Uint8Array.from([7, 8, 9, 10, 11]));
  const third = Math.ceil(frame.length / 3);
  stream.push(frame.subarray(0, third));
  stream.push(frame.subarray(third, third * 2));
  assert.equal(frames.length, 0);
  stream.push(frame.subarray(third * 2));
  assert.equal(frames.length, 1);
  assert.equal(frames[0].msgId, 321);
  assert.deepEqual([...frames[0].payload], [7, 8, 9, 10, 11]);
});

test('two frames plus a partial third', () => {
  const {stream, frames} = collect();
  stream.push(Uint8Array.from([0, 0]));
  const a = encodeFrame(10, Uint8Array.from([1]));
  const b = encodeFrame(11, Uint8Array.from([2]));
  const c = encodeFrame(12, Uint8Array.from([3, 4]));
  const first = new Uint8Array(a.length + b.length + 4);
  first.set(a, 0); first.set(b, a.length); first.set(c.subarray(0, 4), a.length + b.length);
  stream.push(first);
  assert.deepEqual(frames.map(frame => frame.msgId), [10, 11]);
  stream.push(c.subarray(4));
  assert.deepEqual(frames.map(frame => frame.msgId), [10, 11, 12]);
});

test('raw and payload copies survive later chunks', () => {
  const {stream, frames} = collect();
  stream.push(Uint8Array.from([0, 0]));
  stream.push(encodeFrame(77, Uint8Array.from([5, 6, 7])));
  const before = [...frames[0].payload];
  stream.push(encodeFrame(78, Uint8Array.from([8, 9])));
  assert.deepEqual([...frames[0].payload], before);
  assert.deepEqual(before, [5, 6, 7]);
  assert.equal(frames[0].msgId, 77);
});

test('callback throw keeps the throwing frame for the next push', () => {
  const seen = [];
  let throwOnce = true;
  const stream = new SixcubeStream(frame => {
    seen.push(frame.msgId);
    if (frame.msgId === 2 && throwOnce) { throwOnce = false; throw new Error('callback boom'); }
  });
  stream.push(Uint8Array.from([0, 0]));
  const a = encodeFrame(1, Uint8Array.from([1]));
  const b = encodeFrame(2, Uint8Array.from([2]));
  const c = encodeFrame(3, Uint8Array.from([3]));
  const combined = new Uint8Array(a.length + b.length + c.length);
  combined.set(a, 0); combined.set(b, a.length); combined.set(c, a.length + b.length);
  assert.throws(() => stream.push(combined), /callback boom/);
  assert.deepEqual(seen, [1, 2]);
  // Frame 1 is already removed; frame 2 is retried; frame 3 follows.
  stream.push(new Uint8Array(0));
  assert.deepEqual(seen, [1, 2, 2, 3]);
});

test('handshake may be split across chunks', () => {
  const {stream, frames, handshakes} = collect();
  stream.push(Uint8Array.from([0]));
  assert.equal(handshakes(), 0);
  stream.push(Uint8Array.from([0]));
  assert.equal(handshakes(), 1);
  stream.push(encodeFrame(5, Uint8Array.from([1])));
  assert.equal(frames.length, 1);
});

test('zero and under-eight lengths stay rejected', () => {
  const {stream} = collect();
  stream.push(Uint8Array.from([0, 0]));
  assert.throws(() => stream.push(Uint8Array.from([0, 0])), /Bad Sixcube frame length: 0/);
  const {stream: second} = collect();
  second.push(Uint8Array.from([0, 0]));
  assert.throws(() => second.push(Uint8Array.from([7, 0])), /Bad Sixcube frame length: 7/);
});

test('missing handshake throws', () => {
  const {stream} = collect();
  assert.throws(() => stream.push(Uint8Array.from([1, 2, 3])), /handshake/);
});

test('invalid frame length throws after handshake', () => {
  const {stream} = collect();
  stream.push(Uint8Array.from([0, 0]));
  assert.throws(() => stream.push(Uint8Array.from([7, 0, 1, 2, 3, 4])), /Bad Sixcube frame length/);
});

test('encodeFrame validates range and writes the header', () => {
  assert.throws(() => encodeFrame(70000), /out of range/);
  assert.throws(() => encodeFrame(1, new Uint8Array(70000)), /out of range/);
  const frame = encodeFrame(501, Uint8Array.from([1, 2]));
  const view = new DataView(frame.buffer);
  assert.equal(view.getUint16(0, true), frame.length);
  assert.equal(view.getUint16(2, true), 501);
  assert.equal(view.getUint32(4, true), 0);
  assert.deepEqual([...frame.slice(8)], [1, 2]);
});

test('versionProbe carries the AUTH version string', () => {
  const frame = versionProbe();
  const view = new DataView(frame.buffer);
  assert.equal(view.getUint16(2, true), 0x0034);
  assert.match(new TextDecoder().decode(frame.slice(8)), /curVersion=/);
});
