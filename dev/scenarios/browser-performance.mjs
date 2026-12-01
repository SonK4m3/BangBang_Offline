import {setTimeout as delay} from 'node:timers/promises';

async function install(full) {
  const {SixcubeStream} = await import('/html5/sixcube.js');
  const {SpriteSurface} = await import('/html5/sprite_surface.js');
  const {BattleEffects} = await import('/html5/battle_effects.js');
  const {NativeBattleAudio} = await import('/html5/m6_audio.js');
  const probe = {start: performance.now(), frames: [], tasks: [], receives: [], packets: [],
    sends: [], skillLatency: [], pingRtt: [], spriteDraws: [], effectCounts: [], projectileCounts: [], audioSampleMs: []};
  const originals = {push: SixcubeStream.prototype.push, send: WebSocket.prototype.send,
    clear: SpriteSurface.prototype.clear, consume: BattleEffects.prototype.consume, audio: NativeBattleAudio.prototype.sample};
  const callbacks = new Map(), pending = new Map();
  const account = bbM8.snapshot().accountId;
  const self = Object.values(bbM8.snapshot().play.combat.actors).find(actor => actor.accountId === account)?.objectId;
  let raf;
  let pingSent;
  const frame = now => {
    probe.frames.push(now - probe.start);
    raf = requestAnimationFrame(frame);
  };
  raf = requestAnimationFrame(frame);
  const tasks = new PerformanceObserver(list => {
    for (const item of list.getEntries()) probe.tasks.push([item.startTime - probe.start, item.duration]);
  });
  if (PerformanceObserver.supportedEntryTypes.includes('longtask')) tasks.observe({type: 'longtask'});
  else probe.tasks = null;
  if (full) {
    SixcubeStream.prototype.push = function (chunk) {
      if (!callbacks.has(this)) {
        const original = this.onFrame;
        callbacks.set(this, original);
        this.onFrame = packet => {
          const at = performance.now(), view = new DataView(packet.payload.buffer, packet.payload.byteOffset);
          original(packet);
          const observed = performance.now();
          probe.packets.push([at - probe.start, packet.msgId, packet.raw.length, observed - at]);
          if (packet.msgId === 1003 && pingSent !== undefined) {
            probe.pingRtt.push(observed - pingSent);
            pingSent = undefined;
          }
          if (packet.msgId === 1572 && packet.payload.length >= 26 && view.getUint32(22, true) === self) {
            const slot = view.getUint8(4), sent = pending.get(slot);
            if (sent !== undefined && observed - sent < 500) probe.skillLatency.push([slot, observed - sent]);
            pending.delete(slot);
          }
        };
      }
      const at = performance.now();
      try { return originals.push.call(this, chunk); }
      finally { probe.receives.push([at - probe.start, chunk.length, performance.now() - at]); }
    };
    WebSocket.prototype.send = function (bytes) {
      const at = performance.now();
      if (ArrayBuffer.isView(bytes) && bytes.byteLength >= 8) {
        const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
        const mid = view.getUint16(2, true);
        if (mid === 61) pingSent = at;
        if (mid === 503 && bytes.byteLength >= 21) pending.set(view.getUint8(16), at);
        if (mid === 510) pending.set(0, at);
        probe.sends.push([at - probe.start, mid, bytes.byteLength, this.bufferedAmount]);
      }
      return originals.send.call(this, bytes);
    };
    SpriteSurface.prototype.clear = function () {
      probe.spriteDraws.push(this.drawCalls);
      return originals.clear.call(this);
    };
    BattleEffects.prototype.consume = function (events, state, geometry) {
      const result = originals.consume.call(this, events, state, geometry);
      probe.effectCounts.push(this.effects.length);
      probe.projectileCounts.push(Object.keys(state.projectiles).length);
      return result;
    };
    NativeBattleAudio.prototype.sample = function () {
      const at = performance.now();
      try { return originals.audio.call(this); }
      finally { probe.audioSampleMs.push(performance.now() - at); }
    };
  }
  return () => {
    cancelAnimationFrame(raf);
    tasks.disconnect();
    for (const [stream, callback] of callbacks) stream.onFrame = callback;
    SixcubeStream.prototype.push = originals.push;
    WebSocket.prototype.send = originals.send;
    SpriteSurface.prototype.clear = originals.clear;
    BattleEffects.prototype.consume = originals.consume;
    NativeBattleAudio.prototype.sample = originals.audio;
    const {view, latencyMs} = bbM8.snapshot();
    return {...probe, elapsed: performance.now() - probe.start, latencyMs,
      view: {backend: view.backend, renderer: view.renderer, audio: view.audio, drawMs: view.drawMs}};
  };
}

const percentile = values => {
  const ordered = values.toSorted((a, b) => a - b);
  return ordered.length ? Object.fromEntries([50, 95, 99].map(p =>
    ['p' + p, ordered[Math.ceil(ordered.length * p / 100) - 1]])) : null;
};

export async function profileBrowser(clients, save) {
  const [viewer] = clients;
  const controls = await Promise.all(clients.map(async client => [client, await client.evaluate(
    "(() => { const r=document.querySelector('#battle-canvas').getBoundingClientRect(); return [Math.round(r.x+r.width*.63),Math.round(r.y+r.height*.52)]; })()")]));
  async function actions() {
    for (const [client, [x, y]] of controls) await client.call('Input.dispatchMouseEvent', {type: 'mouseMoved', x, y});
    await Promise.all(controls.map(async ([client, [x, y]]) => {
      const cast = async () => {
        const key = {key: 'e', code: 'KeyE', windowsVirtualKeyCode: 69, nativeVirtualKeyCode: 69};
        await client.call('Input.dispatchKeyEvent', {type: 'keyDown', ...key});
        await client.call('Input.dispatchKeyEvent', {type: 'keyUp', ...key});
      };
      await cast();
      for (let i = 0; i < 8; i++) {
        await client.call('Input.dispatchMouseEvent', {type: 'mousePressed', x, y, button: 'left', clickCount: 1});
        await delay(100);
        await client.call('Input.dispatchMouseEvent', {type: 'mouseReleased', x, y, button: 'left', clickCount: 1});
        if (i === 4) await cast();
        await delay(880);
      }
    }));
  }
  const results = {};
  for (const [name, full, combat] of [['idle', true, false], ['combatLight', false, true], ['combat', true, true],
    ['combatProfile', true, true]]) {
    // Let cooldowns and effects age between windows. The first browser alone is profiled.
    await delay(6500);
    const profile = name === 'combatProfile';
    const before = await viewer.call('Runtime.getHeapUsage');
    const gc = [];
    let complete;
    const finished = new Promise(resolve => { complete = resolve; });
    const unsubscribe = profile ? viewer.observe(({method, params}) => {
      if (method === 'Tracing.tracingComplete') complete();
      if (method === 'Tracing.dataCollected') {
        for (const item of params.value)
          if (/^(V8\.GC|MinorGC|MajorGC)/.test(item.name) && item.dur != null)
            gc.push({name: item.name, ts: item.ts, dur: item.dur, pid: item.pid, tid: item.tid});
      }
    }) : () => {};
    if (profile) {
      await viewer.call('Profiler.enable');
      await viewer.call('Profiler.start');
      await viewer.call('Tracing.start', {categories: 'devtools.timeline,v8', transferMode: 'ReportEvents'});
    }
    await viewer.evaluate(`(async () => { globalThis.__bbPerfEnd = await (${install})(${full}); return true; })()`);
    await Promise.all([delay(10000), combat && actions()]);
    const raw = await viewer.evaluate('(() => { const end=globalThis.__bbPerfEnd; delete globalThis.__bbPerfEnd; return end(); })()');
    if (profile) {
      await viewer.call('Tracing.end');
      // A timeout is an evidence failure. Avoid an unbounded wait on DevTools.
      await Promise.race([finished, delay(10000).then(() => { throw new Error('Chromium trace did not finish'); })]);
      unsubscribe();
      await save('browser-cpu-profile.cpuprofile', (await viewer.call('Profiler.stop')).profile);
      await save('browser-gc-events.json', gc);
    }
    const intervals = raw.frames.slice(1).map((value, index) => value - raw.frames[index]);
    results[name] = {raw, heapBefore: before, heapAfter: await viewer.call('Runtime.getHeapUsage'),
      fps: raw.frames.length / (raw.elapsed / 1000), frameMs: percentile(intervals),
      packetDispatchMs: percentile(raw.packets.map(row => row[3])),
      receiveMs: percentile(raw.receives.map(row => row[2])),
      skillSendToApplyMs: percentile(raw.skillLatency.map(row => row[1])),
      pingRttMs: percentile(raw.pingRtt), audioSampleMs: percentile(raw.audioSampleMs),
      spriteDraws: percentile(raw.spriteDraws), tasks: raw.tasks?.length ?? null};
    await save('performance-browser.json', results);
  }
  return results.combat.raw.sends.some(([, mid]) => [503, 510].includes(mid))
    && results.combat.raw.skillLatency.length > 0 && results.combat.raw.frames.length > 1;
}
