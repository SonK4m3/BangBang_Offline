/* Bang Bang HTML5 M1 transport: records the original wire protocol, not gameplay. */
export class SixcubeStream {
  constructor(onFrame = () => {}, onHandshake = () => {}) {
    this.onFrame = onFrame;
    this.onHandshake = onHandshake;
    this.buffer = new Uint8Array(0);
    this.ready = false;
  }
  push(chunk) {
    if (!(chunk instanceof Uint8Array)) chunk = new Uint8Array(chunk);
    const next = new Uint8Array(this.buffer.length + chunk.length);
    next.set(this.buffer, 0); next.set(chunk, this.buffer.length);
    this.buffer = next;
    if (!this.ready) {
      if (this.buffer.length < 2) return;
      if (this.buffer[0] !== 0 || this.buffer[1] !== 0)
        throw new Error('Expected Flash CNetConnection 00 00 handshake');
      this.buffer = this.buffer.slice(2);
      this.ready = true;
      this.onHandshake();
    }
    // One cursor over the reassembled buffer; compact the tail once per push
    // instead of copying the remaining buffer after every packet. raw/payload
    // stay independent copies per the framing contract.
    let offset = 0;
    try {
      while (this.buffer.length - offset >= 2) {
        const length = this.buffer[offset] | (this.buffer[offset + 1] << 8);
        if (length < 8 || length > 65535) throw new Error('Bad Sixcube frame length: ' + length);
        const end = offset + length;
        if (this.buffer.length < end) break;
        const msgId = this.buffer[offset + 2] | (this.buffer[offset + 3] << 8);
        const raw = this.buffer.slice(offset, end);
        this.onFrame({ msgId, payload: this.buffer.slice(offset + 8, end), raw });
        offset = end;
      }
    } finally {
      // On a throw, keep the old consumer contract: frames already delivered are
      // removed, the frame whose callback threw stays for a later push.
      if (offset) this.buffer = this.buffer.slice(offset);
    }
    if (this.buffer.length > 1024 * 1024) throw new Error('Stream buffer overflow');
  }
}
export function encodeFrame(msgId, payload = new Uint8Array()) {
  if (!(payload instanceof Uint8Array)) payload = new Uint8Array(payload);
  const size = payload.length + 8;
  if (size > 65535 || msgId < 0 || msgId > 65535 || !Number.isInteger(msgId)) throw Error('Frame out of range');
  const frame = new Uint8Array(size);
  const dv = new DataView(frame.buffer);
  dv.setUint16(0, size, true); dv.setUint16(2, msgId, true); dv.setUint32(4, 0, true);
  frame.set(payload, 8);
  return frame;
}
export function versionProbe() {
  // Diagnostic only: triggers the AUTH version-ack branch of sixcube_server.py.
  return encodeFrame(0x0034, new TextEncoder().encode('curVersion=1.0.1.8480'));
}
