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
