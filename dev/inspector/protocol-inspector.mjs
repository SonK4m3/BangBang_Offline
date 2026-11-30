/** Bounded, opt-in observation of existing Sixcube frames.
 * This module records framing metadata only. It never stores raw payloads. */
const MAX_EVENTS = 512;
const MAX_BUFFER = 1024 * 1024;
const bytesOf = value => {
  if (value instanceof Uint8Array) return value;
  if (value instanceof ArrayBuffer) return new Uint8Array(value);
  if (ArrayBuffer.isView(value)) return new Uint8Array(value.buffer, value.byteOffset, value.byteLength);
  if (typeof value === 'string') {
    try { return Uint8Array.from(Buffer.from(value, 'base64')); } catch { return null; }
  }
  return null;
};
export function createProtocolInspector(runId, {maxEvents = MAX_EVENTS} = {}) {
  let enabled = false, sequence = 0;
  const events = [], buffers = new Map();
  const push = event => {
    events.push(Object.freeze({schemaVersion: 1, runId, eventId: `event-${++sequence}`,
      timestamp: new Date().toISOString(), ...event}));
    while (events.length > Math.max(1, Math.min(MAX_EVENTS, maxEvents))) events.shift();
  };
  const parse = (source, direction, transport, chunk) => {
    if (typeof chunk === 'string' && chunk.length > Math.ceil(MAX_BUFFER / 3) * 4) return;
    const incoming = bytesOf(chunk);
    if (!incoming) { push({source, direction, transport, messageType: null, decodeStatus: 'invalid-chunk', unknown: true, sizeBytes: null}); return; }
    const stream = source + ':' + direction;
    if (!buffers.has(stream) && buffers.size >= 32) return;
    const previous = buffers.get(stream) || new Uint8Array();
    if (incoming.length > MAX_BUFFER || previous.length + incoming.length > MAX_BUFFER) {
      buffers.delete(stream);
      push({source, direction, transport, messageType: null, decodeStatus: 'buffer-overflow', unknown: true, sizeBytes: incoming.length});
      return;
    }
    const merged = new Uint8Array(previous.length + incoming.length);
    merged.set(previous); merged.set(incoming, previous.length);
    let offset = 0;
    if (merged.length >= 2 && merged[0] === 0 && merged[1] === 0) {
      push({source, direction, transport, messageType: null, decodeStatus: 'handshake', unknown: false, sizeBytes: 2}); offset = 2;
    }
    while (merged.length - offset >= 2) {
      const length = merged[offset] | (merged[offset + 1] << 8);
      if (length < 8 || length > 65535) {
        push({source, direction, transport, messageType: null, decodeStatus: 'invalid-frame-length', unknown: true, sizeBytes: 2});
        offset = merged.length; break;
      }
      if (merged.length - offset < length) break;
      const msgId = merged[offset + 2] | (merged[offset + 3] << 8);
      const prefix = direction === 'outbound' ? 'C' : direction === 'inbound' ? 'S' : 'M';
      const messageType = `${prefix}${msgId}`;
      const knownHeader = ['C501', 'S1554', 'S1564'].includes(messageType);
      const fields = {};
      if (messageType === 'C501' && length === 17) {
        const view = new DataView(merged.buffer, offset + 8, 9);
        fields.startX = view.getUint16(0, true);
        fields.startY = view.getUint16(2, true);
        fields.directionCode = view.getUint8(4);
        fields.sceneId = view.getUint32(5, true);
      }
      push({source, direction, transport, messageType, decodeStatus: fields.sceneId != null ? 'decoded' :
        knownHeader ? 'header-only' : 'unknown', unknown: !knownHeader, sizeBytes: length, ...fields});
      offset += length;
    }
    const rest = merged.slice(offset);
    if (rest.length > MAX_BUFFER) { buffers.delete(stream); push({source, direction, transport, messageType: null, decodeStatus: 'buffer-overflow', unknown: true, sizeBytes: rest.length}); }
    else buffers.set(stream, rest);
  };
  return {
    startWindow() { enabled = true; }, openWindow() { enabled = true; },
    stopWindow() { enabled = false; buffers.clear(); }, closeWindow() { enabled = false; buffers.clear(); },
    reset() { events.length = 0; buffers.clear(); sequence = 0; },
    get enabled() { return enabled; }, get events() { return events.slice(); },
    observe(clientName, message = {}) {
      if (!enabled) return;
      const method = message.method || '';
      const params = message.params || {};
      const received = method.endsWith('webSocketFrameReceived');
      const sent = method.endsWith('webSocketFrameSent');
      if ((!received && !sent) || params.response?.opcode !== 2) return;
      const direction = received ? 'inbound' : sent ? 'outbound'
        : message.direction === 'inbound' ? 'inbound' : 'outbound';
      const frame = params.response || params.request || {};
      const payload = message.chunk ?? message.data ?? message.payload ?? frame.payloadData;
      const requestId = params.requestId || message.requestId || 'default';
      const source = `${clientName}:${requestId}`;
      parse(source, direction, message.transport || 'websocket', payload);
    },
    input(clientName, type, key) {
      if (!enabled) return;
      push({source: clientName, direction: 'input', transport: 'browser', messageType: null, decodeStatus: 'input', unknown: false, inputType: typeof type === 'string' ? type : null, key: typeof key === 'string' ? key : null, sizeBytes: null});
    },
  };
}
