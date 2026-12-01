import {click as clickControl, moveUntilObserved} from './controller/game-controller.mjs';
import {spawn, execFile} from 'node:child_process';
import {promisify} from 'node:util';
import {mkdir, readFile, writeFile, unlink, readdir, rm} from 'node:fs/promises';
import {createWriteStream, existsSync} from 'node:fs';
import {join, resolve, dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {randomUUID} from 'node:crypto';
import {cpus, freemem, totalmem} from 'node:os';
import {createConnection} from 'node:net';
import {setTimeout as delay} from 'node:timers/promises';
import {performanceCases} from './scenarios/performance-cases.mjs';

const root = fileURLToPath(new URL('../', import.meta.url));
const command = process.argv[2] ?? 'doctor';
const count = Number(process.env.BB_CLIENTS ?? '2');
const stopStage = command === 'dev:web:multiplayer' ? process.env.BB_SMOKE_STOP_AT ?? 'match' : 'match';
const python = join(root, 'runtime/python/python.exe');
const edge = process.env.BB_BROWSER ?? 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const runs = join(root, '.artifacts/runs');
const runId = randomUUID();
const run = join(runs, runId);
const performanceCase = Object.hasOwn(performanceCases, command) ? performanceCases[command] : undefined;
const startedAt = Date.now();
const inspect = ['inspect-match','inspect-negative'].includes(command);
const scenario = {'inspect-match':'movement-replication','inspect-negative':'assertion-negative',
  'shutdown-negative':'shutdown-negative',verify:'persistence-restart'}[command] ??
  (performanceCase !== undefined ? command : null);
const isolated = scenario ? join(run, 'private') : run;
const protocol = inspect ? (await import('./inspector/protocol-inspector.mjs')).createProtocolInspector(runId) : null;
let tracing = false;
const click = (client, selector) => clickControl(client, selector, waitFor);
const persistent = ['dev:server', 'dev:web', 'dev:editor'].includes(command);
const owned = [];
const sockets = [];
const browserClosers = [];
const checks = [];
const serverEndpoints = new Map();
const exec = promisify(execFile);
const database = join(isolated, 'game.sqlite3');
const state = join(isolated, 'state');
const args = ['-I', '-B', '-X', 'utf8'];
const launcher = join(root, 'server/portable_launcher.py');
// Phase 3B.0 (HB-10): additive runtime measurement. Every OS probe is best effort:
// a failed sample degrades to null and must never change checks, status or exit code.
const serverSamples = new Map(); // owned server child -> {name, pid, peakWorkingSetKiB, cpuUserMs}
let serverSampler = null;
let serverSampling = null;
let hostBeforeSample = null;
async function osQuery(script, timeout = 4000) {
  try {
    const {stdout} = await exec('powershell.exe', ['-NoProfile', '-NonInteractive', '-Command', script],
      {windowsHide: true, timeout});
    return JSON.parse(stdout.trim().replace(/^\uFEFF/, ''));
  } catch { return null; }
}
async function sampleHost() {
  const sampledAt = new Date().toISOString();
  // Static and memory fields use Node's OS query (values agree with Windows reports);
  // only the process count needs a short PowerShell probe because Node has no equivalent.
  const probe = ["$ErrorActionPreference = 'SilentlyContinue'", '$count = @(Get-Process).Count',
    '[pscustomobject]@{processCount=$count} | ConvertTo-Json -Compress'].join('; ');
  const data = await osQuery(probe);
  const processors = cpus();
  return {cpuModel: processors[0]?.model?.trim() || null, cpuCount: processors.length || null,
    totalMemMiB: Math.round(totalmem() / 1048576), freeMemMiB: Math.round(freemem() / 1048576),
    processCount: Number.isInteger(data?.processCount) && data.processCount >= 0 ? data.processCount : null,
    sampledAt};
}
function serverProbe(ids) {
  return [
    '$rows = @(foreach ($procId in @(' + ids.join(',') + ')) { try { $p = Get-Process -Id $procId ' +
      '-ErrorAction Stop; [pscustomobject]@{pid=$procId; peakWorkingSetKiB=[math]::Round($p.PeakWorkingSet64 / 1024); ' +
      'cpuUserMs=[math]::Round($p.UserProcessorTime.TotalMilliseconds)} } catch {} })',
    'if ($rows.Count -gt 0) { $rows | ConvertTo-Json -Compress } else { "[]" }',
  ].join('; ');
}
// Peak working set is the OS lifetime peak and CPU is cumulative user-mode processor
// time, so both are approximate upper bounds rather than interval averages.
function sampleServers() {
  if (serverSampling) return serverSampling;
  const active = [...serverSamples.entries()]
    .filter(([child]) => child.pid && child.exitCode === null && child.signalCode === null);
  if (!active.length) return Promise.resolve();
  serverSampling = (async () => {
    try {
      const data = await osQuery(serverProbe(active.map(([, sample]) => sample.pid)));
      const rows = Array.isArray(data) ? data : data ? [data] : [];
      const byPid = new Map(rows.map(row => [Number(row.pid), row]));
      for (const [, sample] of active) {
        const row = byPid.get(sample.pid);
        if (!row) continue;
        const peak = Number(row.peakWorkingSetKiB);
        if (Number.isFinite(peak) && peak >= 0)
          sample.peakWorkingSetKiB = Math.max(sample.peakWorkingSetKiB ?? 0, Math.round(peak));
        const cpu = Number(row.cpuUserMs);
        if (Number.isFinite(cpu) && cpu >= 0) sample.cpuUserMs = Math.round(cpu);
      }
    } catch { /* Sampling is optional. */ }
    finally { serverSampling = null; }
  })();
  return serverSampling;
}
function beginServerSampling(name, child) {
  serverSamples.set(child, {name, pid: child.pid ?? null, peakWorkingSetKiB: null, cpuUserMs: null});
  child.once('close', () => {
    // Poll only while at least one owned server child is still running.
    if (![...serverSamples.keys()].some(other => other.exitCode === null && other.signalCode === null))
      stopServerSampler();
  });
  if (!serverSampler) {
    const timer = setInterval(() => { void sampleServers(); }, 2000);
    timer.unref?.();
    serverSampler = timer;
  }
  void sampleServers();
}
function stopServerSampler() {
  if (serverSampler) { clearInterval(serverSampler); serverSampler = null; }
}
async function bundledPythonVersion() {
  try {
    if (!existsSync(python)) return null;
    const {stdout, stderr} = await exec(python, [...args, '--version'], {timeout: 4000, windowsHide: true});
    const match = /Python\s+(\d+\.\d+\.\d+)/.exec(String(stdout || stderr));
    return match ? match[1] : null;
  } catch { return null; }
}
function requestedPort(name) {
  const value = Number(process.env[name]);
  return Number.isInteger(value) && value > 0 ? value : null;
}
function readyHttpPort() {
  for (const metadata of serverEndpoints.values()) {
    try {
      const port = Number(new URL(metadata.url).port);
      if (Number.isInteger(port) && port > 0) return port;
    } catch { /* Ignore malformed metadata; the field is optional. */ }
  }
  return null;
}
const record = (name, status, observed) => {
  checks.push({name, status, observed});
  console.log(status, name, observed);
};
async function waitFor(label, probe, ms = 30000) {
  const until = Date.now() + ms;
  while (Date.now() < until) {
    const value = await probe();
    if (value) return value;
    await delay(250);
  }
  throw new Error('Timed out: ' + label);
}
function start(name, executable, parameters, visible = false) {
  const child = spawn(executable, parameters, {
    cwd: root, windowsHide: !visible, stdio: [name.startsWith('server') ? 'pipe' : 'ignore', 'pipe', 'pipe'],
    env: {...process.env, BB_LOCAL_ASSETS_ONLY: '1'},
  });
  owned.push({name, child});
  if (name.startsWith('server')) beginServerSampling(name, child);
  child.on('error', () => {});
  // Browser command lines and diagnostics can contain profile or session data.
  if (name.startsWith('server')) {
    child.stdin.on('error', () => {});
    const log = createWriteStream(join(run, name + '.log'));
    child.stdout.pipe(log, {end: false});
    child.stderr.pipe(log, {end: false});
    child.once('close', () => log.end());
  } else {
    child.stdout.resume();
    child.stderr.resume();
  }
  return child;
}
async function doctor() {
  if (!existsSync(python)) throw new Error('Restore runtime/python from the portable distribution');
  const result = await exec(python, [...args, launcher, '--check'], {cwd: root, timeout: 20000});
  await writeFile(join(run, 'doctor.log'), result.stdout + result.stderr);
  record('doctor', 'PASS', 'Bundled Python, SQLite quick check and accelerator startup. Exit 0.');
}
async function server(restart = false) {
  const code = 'import sqlite3,sys; from pathlib import Path; a=sqlite3.connect(Path(sys.argv[1]).as_uri()+"?mode=ro",uri=True); b=sqlite3.connect(sys.argv[2]); a.backup(b); b.close(); a.close()';
  if (!restart) await exec(python, [...args, '-c', code, join(root, 'data/bangbang.sqlite3'), database], {timeout: 30000});
  const child = start(restart ? 'server-restart' : 'server', python, [...args, launcher, '--dev-stdin-stop', ...(inspect ? ['--dev-inspector','--dev-protocol-trace'] : []), '--no-browser', '--database', database,
    '--state-dir', state, '--admin-key', join(isolated, 'admin.key'),
    '--http-start', process.env.BB_HTTP_START ?? '19083', '--native-start', process.env.BB_NATIVE_START ?? '49119']);
  const metadata = await waitFor('owned server readiness', async () => {
    if (!child.pid || child.exitCode !== null) throw new Error('Server exited before readiness');
    try {
      const meta = JSON.parse(await readFile(join(state, 'ready.json'), 'utf8'));
      if (meta.pid !== child.pid) return false;
      const response = await fetch(meta.url + '/health', {signal: AbortSignal.timeout(1200)});
      const health = await response.json();
      return response.ok && health.ok && health.instance === meta.instance && meta;
    } catch { return false; }
  });
  record('server', 'PASS', 'Owned launcher and matching /health instance');
  serverEndpoints.set(child, metadata);
  return metadata.url;
}
async function browser(name, url, visible = false) {
  const profile = join(isolated, name);
  const child = start(name, edge, [...(visible ? [] : ['--headless=new']), '--remote-debugging-port=0', '--no-first-run',
    '--disable-background-networking', '--disable-sync', '--window-size=1280,900', '--user-data-dir=' + profile, 'about:blank'], visible);
  const port = await waitFor(name + ' DevTools', async () => {
    if (!child.pid || child.exitCode !== null) throw new Error(name + ' exited');
    try { return (await readFile(join(profile, 'DevToolsActivePort'), 'utf8')).split('\n')[0].trim(); }
    catch { return false; }
  });
  const targets = await (await fetch('http://127.0.0.1:' + port + '/json/list', {signal: AbortSignal.timeout(3000)})).json();
  const ws = new WebSocket(targets.find(target => target.type === 'page').webSocketDebuggerUrl);
  sockets.push(ws);
  await waitFor(name + ' DevTools socket', () => ws.readyState === WebSocket.OPEN, 5000);
  let index = 0;
  const pending = new Map();
  const events = [];
  const observers = new Set();
  const flush = () => writeFile(join(run, name + '.json'), JSON.stringify(events, null, 2));
  ws.addEventListener('message', ({data}) => {
    const msg = JSON.parse(data);
    for (const observe of observers) observe(msg);
    pending.get(msg.id)?.(msg);
    if (tracing) protocol.observe(name, msg);
    // Keep event counts and error classes only. Never persist URLs, payloads or console arguments.
    if (msg.method === 'Network.loadingFailed' && msg.params.canceled) events.push('Network.canceled');
    else if (msg.method === 'Network.loadingFailed')
      events.push('Network.loadingFailed ' + (/^net::ERR_[A-Z0-9_]+$/.test(msg.params.errorText) ? msg.params.errorText : 'unknown'));
    else if (['Runtime.exceptionThrown', 'Network.webSocketCreated', 'Network.webSocketClosed'].includes(msg.method))
      events.push(msg.method);
    if (msg.method === 'Runtime.consoleAPICalled' && msg.params.type === 'error') events.push('console.error');
  });
  async function call(method, params = {}) {
    const id = ++index;
    let timer;
    try {
      const msg = await new Promise((accept, reject) => {
        pending.set(id, accept);
        timer = setTimeout(() => reject(new Error(name + ' CDP timeout: ' + method)), 30000);
        ws.send(JSON.stringify({id, method, params}));
      });
      if (msg.error || msg.result?.exceptionDetails) throw new Error(name + ' failed: ' + method);
      return msg.result;
    } finally { clearTimeout(timer); pending.delete(id); }
  }
  const evaluate = async expression => (await call('Runtime.evaluate', {expression, awaitPromise: true, returnByValue: true})).result.value;
  await call('Runtime.enable');
  await call('Network.enable');
  if (command === 'perf-browser-2' && process.env.BB_PERF_RENDERER === 'canvas')
    await call('Page.addScriptToEvaluateOnNewDocument', {source: "localStorage.setItem('bb-renderer','canvas');"});
  const requestClose = () => {
    if (ws.readyState === WebSocket.OPEN)
      ws.send(JSON.stringify({id: ++index, method: 'Browser.close'}));
  };
  browserClosers.push(requestClose);
  await call('Page.navigate', {url: url + '/html5/'});
  return {evaluate, flush, events, call, observe: callback => {
    observers.add(callback);
    return () => observers.delete(callback);
  }, close: async () => {
    requestClose();
    await waitFor(name + ' exit before restart', () => child.exitCode !== null || child.signalCode !== null, 15000);
  }, screenshot: async (label = name) => {
    const {data} = await call('Page.captureScreenshot');
    await writeFile(join(run, label + '.png'), Buffer.from(data, 'base64'));
  }};
}
async function login(client, username, password = randomUUID()) {
  await waitFor('login form', () => client.evaluate("!!document.querySelector('[data-testid=m8-login]')"), 60000);
  await client.evaluate(`(() => {
    document.querySelector('[data-testid=m8-username]').value = ${JSON.stringify(username)};
    document.querySelector('[data-testid=m8-password]').value = ${JSON.stringify(password)};
    document.querySelector('[data-testid=m8-login]').click();
  })()`);
  await waitFor('authenticated lobby', () => client.evaluate("!!document.querySelector('[data-testid=m8-pvp]')"), 60000);
  return {username, password};
}

async function matchCheckpoint(room, actor) {
  const code = `import hashlib, json, sqlite3, sys
from pathlib import Path
with sqlite3.connect(Path(sys.argv[1]).as_uri() + "?mode=ro", uri=True) as db:
    row = db.execute("SELECT match_uuid, phase, arena, state FROM multiplayer_matches WHERE room_id=?", (int(sys.argv[2]),)).fetchone()
    if row and row[2]:
        players = json.loads(row[3])["multiplayer_players"]
        host = next(p for p in players if p["object_id"] == int(sys.argv[3]))
        print(json.dumps([row[0], row[1], hashlib.sha256(row[2].encode()).hexdigest(), host["state"]["battle"]["entered"]]))
    else:
        print("null")
`;
  const result = await exec(python, [...args, '-c', code, database, String(room), String(actor)], {timeout: 10000});
  return JSON.parse(result.stdout);
}

async function stopWithClients(clients, stage) {
  const closes = client => client.events.filter(event => event === 'Network.webSocketClosed').length;
  const baseline = clients.map(closes);
  const game = owned.find(item => item.name === 'server').child;
  game.stdin.end('stop\n');
  await waitFor(stage + ' GATE/CHAT WebSocket closure',
    () => clients.every((client, index) => closes(client) >= baseline[index] + 2));
  record(stage + ' shutdown', 'PASS', 'Each connected client observed GATE and CHAT closure');
}

if (command === 'dev:stop') {
  try {
    const entries = await readdir(runs, {withFileTypes: true}).catch(error => {
      if (error.code === 'ENOENT') return [];
      throw error;
    });
    const active = [];
    for (const entry of entries) {
      if (!entry.isDirectory() || !/^[a-f0-9-]{36}$/.test(entry.name)) continue;
      const directory = join(runs, entry.name);
      const marker = join(directory, 'active.json');
      try {
        const {pid} = JSON.parse(await readFile(marker, 'utf8'));
        if (!Number.isInteger(pid) || pid <= 0) continue;
        process.kill(pid, 0);
        active.push({directory, marker});
      } catch (error) {
        if (!['ENOENT', 'ESRCH'].includes(error.code)) throw error;
      }
    }
    for (const {directory} of active) await writeFile(join(directory, 'stop.request'), '');
    await waitFor('development server shutdown', () => active.every(({marker}) => !existsSync(marker)), 55000);
    for (const {directory} of active) {
      const report = JSON.parse(await readFile(join(directory, 'report.json'), 'utf8'));
      if (report.exitCode !== 0) throw new Error('Development run failed during shutdown: ' + directory);
    }
    console.log(active.length ? `Stopped ${active.length} development run(s).` : 'No active development runs.');
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
} else {
await mkdir(isolated, {recursive: true});
const drained = new Set();
const failedDrains = new Set();
async function drainServer(name, game) {
    if (game?.pid) {
      if (game.exitCode === null && !game.stdin.writableEnded) game.stdin.end('stop\n');
      try {
        const started = performance.now();
        const endpoint = serverEndpoints.get(game);
        await waitFor('graceful server exit', () => game.exitCode !== null || game.signalCode !== null, 45000);
        if (game.exitCode !== 0 || !endpoint) throw new Error('Server did not confirm an orderly shutdown');
        await waitFor('drain evidence', async () => (await readFile(join(run, name + '.log'), 'utf8')).includes('Development server drained'), 2000);
        for (const port of [Number(new URL(endpoint.url).port), endpoint.native_port]) {
          await new Promise((accept, reject) => {
            const socket = createConnection({host: '127.0.0.1', port});
            socket.setTimeout(1000);
            socket.once('connect', () => { socket.destroy(); reject(new Error('Port still listening: ' + port)); });
            socket.once('timeout', () => socket.destroy(new Error('Port probe timed out')));
            socket.once('error', error => error.code === 'ECONNREFUSED' ? accept() : reject(error));
          });
        }
        drained.add(game);
        record(name + ' graceful shutdown', 'PASS', 'Exit 0 and ports released; exit observation ' + Math.round(performance.now() - started) + ' ms');
      } catch (error) {
        failedDrains.add(game);
        record(name + ' graceful shutdown', 'FAIL', error.message);
        throw error;
      }
    }
}
let stopping;
async function finish() {
  if (stopping) return stopping;
  stopping = (async () => {
    // Phase 3B.0: capture post-run measurements before cleanup drains owned processes.
    const wallMs = Date.now() - startedAt;
    let hostBefore = null;
    let hostAfter = null;
    let pythonVersion = null;
    stopServerSampler();
    try {
      hostBefore = hostBeforeSample ? await hostBeforeSample : null;
      [hostAfter, pythonVersion] = await Promise.all([sampleHost(), bundledPythonVersion()]);
      await serverSampling; // settle an in-flight 2 s sample
      await sampleServers(); // final sample before the server is drained
    } catch { /* Measurement is optional; it must never fail the run. */ }
    for (const {name, child} of owned) {
      if (name.startsWith('server') && !drained.has(child) && !failedDrains.has(child))
        await drainServer(name, child).catch(() => {});
    }
    browserClosers.forEach(close => close());
    if (browserClosers.length) await delay(1500);
    sockets.forEach(socket => socket.close());
    for (const {name, child} of owned.reverse()) {
      if (child.pid && child.exitCode === null && child.signalCode === null) {
        try { await exec('taskkill.exe', ['/PID', String(child.pid), '/T', '/F'], {timeout: 10000}); }
        catch { /* Browser shutdown and taskkill can race. Check the child exit below. */ }
        try { await waitFor(name + ' process exit', () => child.exitCode !== null || child.signalCode !== null, 8000); }
        catch {
          child.kill();
          try { await waitFor(name + ' fallback exit', () => child.exitCode !== null || child.signalCode !== null, 5000); }
          catch { record('cleanup', 'FAIL', name + ' process did not exit'); }
        }
      }
    }
    if (owned.length && !checks.some(check => check.name === 'cleanup'))
      record('cleanup', 'PASS', 'Owned process trees stopped');
    if (inspect && existsSync(join(state, 'protocol-events.jsonl'))) {
      const dest = join(run, 'protocol');
      await mkdir(dest, {recursive:true});
      await writeFile(join(dest,'server.jsonl'), await readFile(join(state, 'protocol-events.jsonl')));
    }
    if (scenario) {
      // The directory is exclusively created for this UUID by the current runner.
      const target = resolve(isolated);
      if (dirname(target) !== resolve(run) || dirname(resolve(run)) !== resolve(runs)) throw new Error('Invalid private directory');
      try { await rm(target, {recursive:true, force:true, maxRetries:6, retryDelay:250}); }
      catch { record('private data cleanup','FAIL','Owned transient files remain'); }
    }
    const status = checks.some(c => c.status === 'FAIL') ? 'FAIL' : checks.some(c => c.status === 'BLOCKED') ? 'BLOCKED' : 'PASS';
    const report = {schemaVersion:2, command, runId, scenario, status, exitCode:status === 'PASS' ? 0 : 1,
      startedAt:new Date(startedAt).toISOString(), durationMs:Date.now()-startedAt, runnerPeakRssKiB:process.resourceUsage().maxRSS,
      checks, limitations:inspect ? ['Independent capture times','No wire correlation identifier','Some server actors absent from client roster'] : [],
      // Phase 3B.0 (HB-10): additive measurement fields; every existing field above is unchanged.
      // sampledAt is the before-run sample; sampledAtAfter is the post-run sample. Nulls mean "not measured".
      host: {cpuModel:hostBefore?.cpuModel ?? hostAfter?.cpuModel ?? null,
        cpuCount:hostBefore?.cpuCount ?? hostAfter?.cpuCount ?? null,
        totalMemMiB:hostBefore?.totalMemMiB ?? hostAfter?.totalMemMiB ?? null,
        freeMemMiBBefore:hostBefore?.freeMemMiB ?? null, freeMemMiBAfter:hostAfter?.freeMemMiB ?? null,
        processCountBefore:hostBefore?.processCount ?? null, processCountAfter:hostAfter?.processCount ?? null,
        sampledAt:hostBefore?.sampledAt ?? null, sampledAtAfter:hostAfter?.sampledAt ?? null},
      server:[...serverSamples.values()].map(({name, pid, peakWorkingSetKiB, cpuUserMs}) =>
        ({name, pid, peakWorkingSetKiB, cpuUserMs})),
      timing:{wallMs},
      // nativePortRequested mirrors the BB_NATIVE_START request, not the port the server may have selected.
      env: {httpPort:readyHttpPort(), nativePortRequested:requestedPort('BB_NATIVE_START'),
        localAssetsOnly:true, nodeVersion:process.version, bundledPythonVersion:pythonVersion}};
    await writeFile(join(run, 'report.json'), JSON.stringify(report, null, 2));
    if (persistent) await unlink(join(run, 'active.json')).catch(error => { if (error.code !== 'ENOENT') throw error; });
    console.log('Evidence:', run);
    if (checks.some(check => ['FAIL','BLOCKED'].includes(check.status))) process.exitCode = 1;
  })();
  return stopping;
}
process.once('SIGINT', () => {
  if (!persistent) record(command, 'FAIL', 'Interrupted');
  void finish();
});
try {
  if (performanceCase) {
    const [players, pattern, seconds, probes = 'full'] = performanceCase;
    const report = join(run, 'performance-server.json');
    await mkdir(run, {recursive: true});
    const result = await exec(process.platform === 'win32' ? python : 'python3', [...args,
      join(root, 'dev/bench_battle.py'), '--players', String(players), '--pattern', pattern,
      '--seconds', String(seconds), '--probes', probes, '--output', report],
    {cwd: root, timeout: (seconds + 90) * 1000, windowsHide: true}).catch(error => {
      if (typeof error.code !== 'number') throw error;
      return error;
    });
    await writeFile(join(run, 'benchmark.log'), result.stdout + result.stderr);
    record('isolated worker benchmark', result.code ? 'FAIL' : 'PASS',
      existsSync(report) ? 'performance-server.json' : 'See benchmark.log');
  } else {
  hostBeforeSample = sampleHost();
  if (!['shutdown-negative','inspect-negative','inspect-match', 'doctor', 'check', 'setup', 'dev:server', 'dev:web', 'dev:editor', 'build:web', 'dev:client', 'dev:multiplayer', 'dev:web:multiplayer', 'test:smoke', 'verify', 'perf-browser-2'].includes(command))
    throw new Error('Unknown command: ' + command);
  if (!['lobby', 'room', 'match'].includes(stopStage)) throw new Error('BB_SMOKE_STOP_AT must be lobby, room, or match');
  await doctor();
  if (!['doctor','check','setup'].includes(command)) {
    const url = await server();
    const web = await fetch(url + '/html5/', {signal: AbortSignal.timeout(3000)});
    if (!web.ok || !web.headers.get('content-type')?.includes('text/html')) throw new Error('HTML entry unavailable');
    await web.arrayBuffer();
    record('web hosting', 'PASS', 'HTTP 200 with HTML MIME type at /html5/');
    if (command === 'shutdown-negative') {
      const child = owned.find(item => item.name === 'server').child;
      child.kill();
      await waitFor('controlled forced shutdown', () => child.exitCode !== null || child.signalCode !== null);
    } else if (persistent) {
      if (command === 'dev:editor') {
        if (!existsSync(edge)) throw new Error('Set BB_BROWSER to an installed Chromium executable');
        const editor = await browser('editor', url, true);
        try {
          await waitFor('editor game page', () => editor.evaluate(`location.href === ${JSON.stringify(url + '/html5/')} && !!document.querySelector('[data-testid=m8-login]')`), 60000);
          await editor.screenshot();
        } finally { await editor.flush(); }
        record('editor launch', 'PASS', 'Visible browser loaded the verified instance game URL and login UI');
      }
      await writeFile(join(run, 'active.json'), JSON.stringify({pid: process.pid}));
      console.log(url + '/html5/', 'Stop with npm run dev:stop or Ctrl+C');
      while (!stopping && !existsSync(join(run, 'stop.request'))) await delay(250);
    } else if (command === 'build:web') {
      const script = await fetch(url + '/html5/app.js', {signal: AbortSignal.timeout(4000)});
      if (!script.ok || !/javascript/.test(script.headers.get('content-type') ?? '') || !(await script.text()).trim())
        throw new Error('Browser entry module unavailable or served with the wrong MIME type');
      record('web package', 'PASS', 'Existing HTML and JavaScript entry points are served with appropriate MIME types');
    } else if (!existsSync(edge)) {
      record('browser', 'BLOCKED', 'Set BB_BROWSER to an installed Chromium executable');
    } else {
      const clients = [];
      let hostCredentials;
      try {
        const total = command === 'dev:client' || command === 'test:smoke' ? 1 :
          ['verify', 'perf-browser-2'].includes(command) ? 2 : count;
        if (!Number.isInteger(total) || total < 2 && !['dev:client','test:smoke'].includes(command) || total > 10)
          throw new Error('Multiplayer requires BB_CLIENTS between 2 and 10');
        for (let i = 0; i < total; i++) {
          const client = await browser('client-' + (i + 1), url);
          clients.push(client);
          const credentials = await login(client, 'phase1_' + randomUUID().slice(0, 12));
          if (i === 0) hostCredentials = credentials;
          record('client ' + (i + 1), 'PASS', 'Isolated browser profile authenticated and reached lobby');
        }
        if (clients.length >= 2 && stopStage === 'lobby') {
          await stopWithClients(clients, 'lobby');
        } else if (clients.length >= 2) {
          const [a,b] = clients;
          await click(a, '[data-testid=m8-pvp]');
          await click(b, '[data-testid=m8-pvp]');
          const joins = c => c.evaluate("Array.from(document.querySelectorAll('[data-testid^=m8-join-]'), x => x.dataset.testid)");
          const existing = await joins(b);
          await click(a, '[data-testid=m81-open-create-room]');
          await click(a, '[data-testid=m8-create-room]');
          await waitFor('host in room', () => a.evaluate("!!document.querySelector('[data-testid=m81-room-close]')"));
          await click(b, '[data-testid=m81337-hall-refresh]');
          const room = await waitFor('new host room on second client', async () => (await joins(b)).find(id => !existing.includes(id)));
          await click(b, `[data-testid="${room}"]`);
          await waitFor('guest in same room', () => b.evaluate("!!document.querySelector('[data-testid=m81-room-close]')"));
          const guestOnHost = () => a.evaluate("!!document.querySelector('[data-testid^=room-move-]')");
          await waitFor('host sees guest roster entry', guestOnHost);
          record('room synchronization', 'PASS', 'Guest joined the newly created room and appeared on the host roster');
          for (const client of clients) await client.screenshot();
          if (stopStage === 'room') {
            await stopWithClients(clients, 'room');
          } else {
          const snapshot = c => c.evaluate(`(() => {
            const s = bbM8.snapshot(), combat = s.play.combat;
            return {phase: s.play.phase, scene: s.play.scene?.sceneId, map: s.play.scene?.mapId,
              account: s.accountId, ready: s.play.render?.supported,
              actors: Object.values(combat?.actors ?? {}).filter(a => !a.removed).map(a =>
                ({account: a.accountId, id: a.objectId, at: a.verifiedPosition && [a.verifiedPosition.x, a.verifiedPosition.y]}))};
          })()`);
          const guestId = (await snapshot(b)).account;
          const roomId = await a.evaluate('bbM8.snapshot().multiplayer.room.room_id');
          const roomState = await a.evaluate('bbM8.snapshot().multiplayer.room.seats.filter(s => s.kind === "human").map(s => s.camp)');
          if (new Set(roomState).size < 2) await click(b, '[data-testid=m82-change-camp]');
          await click(b, '[data-testid=m8-ready]');
          if (await a.evaluate("!document.querySelector('[data-testid=m8-ready]').hidden"))
            await click(a, '[data-testid=m8-ready]');
          await click(a, '[data-testid=m8-start]');
          await Promise.all([a,b].map(async client => {
            await waitFor('tank selection', () => client.evaluate("!!document.querySelector('[data-testid=m8-confirm]')"));
            if (await client.evaluate("!bbM8.snapshot().play.selection?.selectedTankId"))
              await click(client, '[data-testid^=m8-select-]:not([disabled])');
            await click(client, '[data-testid=m8-confirm]');
          }));
          const [host, guest] = await waitFor('two loaded battle scenes', async () => {
            const match = await Promise.all([snapshot(a), snapshot(b)]);
            return match.every(s => s.phase === 'scene' && s.ready && s.actors.some(actor => actor.account === guestId)) && match;
          }, 90000);
          if (!host.scene || host.scene !== guest.scene || host.map !== guest.map ||
              !guest.actors.some(actor => actor.account === host.account))
            throw new Error('Battle views disagree on match identity or participants');
          record('match identity', 'PASS', 'Both loaded the same map, scene and human participants');
          if (command === 'perf-browser-2') {
            const {profileBrowser} = await import('./scenarios/browser-performance.mjs');
            const observed = await profileBrowser([a, b], (name, data) =>
              writeFile(join(run, name), JSON.stringify(data)));
            record('browser combat profile', observed ? 'PASS' : 'FAIL',
              'See performance-browser.json and Chromium CPU/GC artifacts');
            await stopWithClients(clients, 'match');
          } else {
          const remote = s => s.actors.find(actor => actor.account === host.account);
          const initial = remote(guest)?.at;
          if (!initial) throw new Error('Guest has no verified host position');
          async function capture(stage) {
            const {captureClientSnapshot} = await import('./inspector/client-inspector.mjs');
            const {compareClientToServer} = await import('./inspector/state-comparator.mjs');
            const captureStart = Date.now();
            const authority = await waitFor('fresh worker snapshot for room', async () => {
              let data;
              try { data = JSON.parse(await readFile(join(state, 'inspector.json'), 'utf8')); }
              catch (error) { if (error.code === 'ENOENT') return false; throw error; }
              const match = data.matches.find(item => item.roomId === roomId && item.sceneId === host.scene);
              if (!match || data.capturedAtMs < captureStart) return false;
              const {actors, ...identity} = match;
              return {schemaVersion: 1, runId, source: 'server', capturedAt: new Date(data.capturedAtMs).toISOString(),
                worker: data.worker, match: identity, room: {id: match.roomId}, actors, runtimeErrors: data.runtimeErrors};
            }, 7000);
            const views = await Promise.all([a,b].map(c => captureClientSnapshot(c.evaluate, {runId})));
            const comparisons = views.map(view => compareClientToServer(view, authority));
            const dir = join(run, 'snapshots');
            await mkdir(dir, {recursive: true});
            const documents = {server: authority, host: views[0], guest: views[1], comparisons};
            for (const [name, value] of Object.entries(documents))
              await writeFile(join(dir, name + '-' + stage + '.json'), JSON.stringify(value, null, 2));
            const actor = authority.actors.find(item => item.id === remote(guest).id && item.accountId === host.account);
            if (!actor || !Number.isFinite(actor.position?.x) || !Number.isFinite(actor.position?.y) ||
                authority.match.mapId !== host.map || authority.runtimeErrors.length)
              throw new Error('Worker snapshot lacks matching healthy host actor');
            if (views.some(view => view.runtimeErrors.length) || comparisons.some(c =>
              c.checks.some(check => ['fail','missing'].includes(check.status)) ||
              !c.actors.some(row => row.actorKey === 'id:' + actor.id && row.accountId === actor.accountId && row.status === 'measured')))
              throw new Error('Missing correlated human host observation');
            return actor.position;
          }
          const authoritativeBefore = inspect && await capture('before');
          tracing = inspect;
          protocol?.startWindow();
          const moved = await moveUntilObserved(a, async () => remote(await snapshot(b)), initial, waitFor, protocol);
          await writeFile(join(run, 'match.json'), JSON.stringify({scene: host.scene, map: host.map, actor: moved.id, before: initial, after: moved.at}, null, 2));
          if (inspect) {
            const after = await capture('after');
            tracing = false;
            protocol.stopWindow();
            const traceDir = join(run, 'protocol');
            await mkdir(traceDir, {recursive: true});
            await writeFile(join(traceDir, 'browser.jsonl'), protocol.events.map(e => JSON.stringify(e)).join('\n') + '\n');
            if (after.x === authoritativeBefore.x && after.y === authoritativeBefore.y)
              throw new Error('Authoritative host position did not change');
            const network = await waitFor('validated movement trace', async () => {
              let raw;
              try { raw = await readFile(join(state, 'protocol-events.jsonl'), 'utf8'); }
              catch (error) { if (error.code === 'ENOENT') return false; throw error; }
              const lines = raw.split('\n').slice(0,-1).filter(Boolean).map(line => JSON.parse(line));
              return lines.some(e => e.source === 'server-worker' && e.messageType === 'C501' && e.actorId === moved.id) &&
                lines.some(e => e.source === 'html5-bridge' && e.messageType === 'C501' && e.profileId === host.account) && lines;
            }, 5000);
            const browserEvents = protocol.events;
            if (!browserEvents.some(e => e.source.startsWith('client-1:') && e.messageType === 'C501' && e.sceneId === host.scene) ||
                !browserEvents.some(e => e.source.startsWith('client-2:') && ['S1554','S1564'].includes(e.messageType)) ||
                !network.some(e => e.source === 'server-worker' && ['S1554','S1564'].includes(e.messageType)))
              throw new Error('Movement trace lacks a browser or worker boundary');
            const timeline = [...browserEvents, ...network.map(e => ({...e, runId, timestamp: new Date(e.timestampMs).toISOString()}))]
              .sort((a,b) => a.timestamp.localeCompare(b.timestamp));
            await writeFile(join(traceDir, 'events.jsonl'), timeline.map(e => JSON.stringify(e)).join('\n') + '\n');
            record('movement trace','PASS','Browser input, C501 on browser/bridge/worker and remote server updates observed');
            if (command === 'inspect-negative') {
              record('controlled expectation', after.x === authoritativeBefore.x && after.y === authoritativeBefore.y ? 'PASS' : 'FAIL',
                'Expected stationary host after observed movement (deliberately incorrect)');
            }
            record('worker movement', 'PASS', 'Matched worker actor changed position after browser input');
          }
          record('match movement', 'PASS', 'Guest observed changed verified host coordinates after keyboard input');
          await Promise.all([a.screenshot('match-host'), b.screenshot('match-guest')]);
          await click(b, '#robo-exit');
          await waitFor('guest exited match', async () => (await snapshot(b)).phase === 'lobby');
          record('match exit', 'PASS', 'Guest used the existing battle exit');
          const hostPhase = (await snapshot(a)).phase;
          if (hostPhase !== 'scene') throw new Error('Host left the match before the shutdown check');
          await stopWithClients([a,b], 'match');
          if (command === 'verify') {
            const game = owned.find(item => item.name === 'server').child;
            await drainServer('server', game);
            const saved = await matchCheckpoint(roomId, moved.id);
            if (saved?.[1] !== 'battle' || saved[3] !== false)
              throw new Error('Missing final host disconnect state in unfinished match checkpoint');
            await Promise.all(clients.map(client => client.close()));
            const reloaded = await browser('restart-host', await server(true));
            clients.push(reloaded);
            await login(reloaded, hostCredentials.username, hostCredentials.password);
            const recovered = await matchCheckpoint(roomId, moved.id);
            const hostAfter = await snapshot(reloaded);
            if (hostAfter.account !== host.account || hostAfter.phase !== 'lobby' ||
                recovered?.[0] !== saved[0] || recovered?.[1] !== 'interrupted' || recovered?.[2] !== saved[2] || recovered?.[3] !== false)
              throw new Error('Restart did not close the same saved match and return its host to the lobby');
            await writeFile(join(run, 'restart.json'), JSON.stringify({roomId, before: saved, after: recovered, hostPhase: hostAfter.phase}, null, 2));
            record('same-save recovery', 'PASS', 'Same host reached lobby; saved match marked interrupted with unchanged arena checkpoint');
          }
          }
          }
        } else {
          await clients[0].screenshot();
        }
        for (const client of clients)
          if (client.events.includes('Runtime.exceptionThrown')) throw new Error('Uncaught browser runtime exception');
      } finally { await Promise.all(clients.map(client => client.flush())); }
    }
  }
  }
} catch (error) {
  record(command, 'FAIL', error.code ? String(error.code) : error.message);
} finally {
  await finish();
}
}
