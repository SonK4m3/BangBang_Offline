import {spawn} from 'node:child_process';
import {readFile} from 'node:fs/promises';
import {existsSync} from 'node:fs';
import {join, resolve, basename} from 'node:path';
import {fileURLToPath} from 'node:url';
import {performanceCases} from './performance-cases.mjs';

const root = fileURLToPath(new URL('../../', import.meta.url));
const bootstrap = join(root, 'dev', 'bootstrap.mjs');
const runsRoot = resolve(root, '.artifacts', 'runs');
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
const definitions = Object.freeze({
  'movement-replication': {command: 'inspect-match', expect: 'pass'},
  'persistence-restart': {command: 'verify', expect: 'pass'},
  'assertion-negative': {command: 'inspect-negative', expect: 'negative', failedCheck: 'controlled expectation'},
  'shutdown-negative': {command: 'shutdown-negative', expect: 'negative', failedCheck: 'server graceful shutdown'},
  ...Object.fromEntries(Object.keys(performanceCases).map(id => [id, {command: id, expect: 'pass', benchmark: true}])),
});

function usageError(message) { const error = new Error(message); error.code = 'USAGE'; throw error; }
function runPath(runId) {
  if (!UUID.test(runId)) usageError('run-id must be a UUID');
  const path = resolve(runsRoot, runId, 'report.json');
  if (!path.startsWith(runsRoot + '\\') && !path.startsWith(runsRoot + '/')) usageError('invalid run-id');
  return path;
}
async function readReport(runId) {
  return JSON.parse(await readFile(runPath(runId), 'utf8'));
}
function check(report, name) { return (report?.checks || []).find(row => row.name === name) || null; }
function expectedResult(definition, report, exitCode) {
  if (definition.expect === 'pass') return exitCode === 0 && report?.exitCode === 0;
  const failed = check(report, definition.failedCheck);
  const cleanup = check(report, 'cleanup');
  return exitCode === 1 && report?.exitCode === 1 && failed?.status === 'FAIL' && cleanup?.status === 'PASS' &&
    report.checks.every(row => row === failed || row.status === 'PASS');
}
async function execute(id) {
  const definition = definitions[id];
  if (!Object.hasOwn(definitions,id)) usageError(`unknown scenario: ${id}`);
  const child = spawn(process.execPath, [bootstrap, definition.command], {
    cwd: root, env: process.env, windowsHide: true, stdio: ['ignore', 'pipe', 'pipe'],
  });
  let stdout = '', stderr = '';
  child.stdout.on('data', chunk => { stdout += chunk; });
  child.stderr.on('data', chunk => { stderr += chunk; });
  const exitCode = await new Promise(resolveExit => child.once('close', code => resolveExit(Number.isInteger(code) ? code : 1)));
  const evidence = [...stdout.matchAll(/Evidence:\s*([^\r\n]+)/gi)].at(-1)?.[1]?.trim();
  const runId = evidence ? basename(evidence.replace(/[\\/]$/, '')) : null;
  let report = null;
  if (runId && UUID.test(runId) && existsSync(runPath(runId))) report = await readReport(runId);
  const pass = expectedResult(definition, report, exitCode);
  return {scenario: id, command: definition.command, status: pass ? 'PASS' : 'FAIL', exitCode,
    runId, failedCheck: definition.failedCheck ?? null,
    report: report ? {exitCode: report.exitCode, checks: report.checks} : null,
    stderr: stderr.trim() || undefined};
}
async function main(argv) {
  const [action, value] = argv;
  if (action === 'scenario:list') return {scenarios: Object.entries(definitions).map(([id, definition]) => ({id, command: definition.command, expectation: definition.expect}))};
  if (action === 'scenario:report') {
    if (!value) usageError('scenario:report requires a run-id');
    return {runId: value, report: await readReport(value)};
  }
  if (action === 'scenario:run') return execute(value);
  if (action === 'inspect:game' || action === 'inspect:protocol') {
    runPath(value);
    const directory = join(runsRoot, value);
    if (action === 'inspect:protocol') {
      const raw = await readFile(join(directory,'protocol','events.jsonl'),'utf8');
      return {runId:value, events:raw.trim().split('\n').filter(Boolean).map(line => JSON.parse(line))};
    }
    const snapshots = {};
    for (const phase of ['before','after']) {
      snapshots[phase] = {};
      for (const source of ['host','guest','server','comparisons'])
        snapshots[phase][source] = JSON.parse(await readFile(join(directory,'snapshots',source+'-'+phase+'.json'),'utf8'));
    }
    return {runId:value,snapshots};
  }
  if (action === 'playtest') {
    const results = [];
    for (const [id, definition] of Object.entries(definitions))
      if (!definition.benchmark) results.push(await execute(id));
    return {status: results.every(result => result.status === 'PASS') ? 'PASS' : 'FAIL', results};
  }
  usageError('usage: scenario:list | scenario:run <id> | scenario:report <run-id> | inspect:game | inspect:protocol | playtest');
}
try {
  const result = await main(process.argv.slice(2));
  process.stdout.write(JSON.stringify(result) + '\n');
  if (result.status === 'FAIL') process.exitCode = 1;
  else if (process.argv[2] === 'scenario:run') process.exitCode = result.exitCode;
} catch (error) {
  process.stderr.write(`${error.message}\n`);
  process.exitCode = 2;
}

