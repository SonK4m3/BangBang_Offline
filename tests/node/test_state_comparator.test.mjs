// Characterization tests for dev/inspector/state-comparator.mjs (Phase 3B.0).
// Pins identity fallback, missing-row and tolerance semantics so later inspector
// changes can be diffed.
import test from 'node:test';
import assert from 'node:assert/strict';
import {compareClientToServer} from '../../dev/inspector/state-comparator.mjs';

function snapshots({clientMatchId = null, serverActorX = 10, clientActor = {}} = {}) {
  const client = {
    runId: 'run-1',
    room: {id: 7},
    match: {id: clientMatchId, sceneId: 42, mapId: 19},
    actors: [{id: 1, accountId: 30000797, observedPosition: {x: 10, y: 10},
      stateType: 'observed', captureAgeMs: 5, ...clientActor}],
  };
  const server = {
    runId: 'run-1',
    room: {id: 7},
    match: {id: 'match-1', sceneId: 42, mapId: 19},
    actors: [{id: 1, accountId: 30000797, authoritativePosition: {x: serverActorX, y: 10},
      stateType: 'authoritative'}],
  };
  return {client, server};
}

test('match id fallback is explicit and keeps comparison incomplete', () => {
  const {client, server} = snapshots();
  const result = compareClientToServer(client, server);
  const matchCheck = result.checks.find(check => check.field === 'match.id');
  assert.equal(matchCheck.status, 'fallback');
  assert.equal(result.status, 'incomplete');
  const actor = result.actors.find(row => row.actorKey === 'id:1');
  assert.equal(actor.status, 'measured');
  assert.equal(actor.delta, 0);
  assert.equal(actor.stateType, 'observed');
});

test('matching identity passes', () => {
  const {client, server} = snapshots({clientMatchId: 'match-1'});
  const result = compareClientToServer(client, server);
  assert.equal(result.checks.find(check => check.field === 'match.id').status, 'pass');
  assert.equal(result.status, 'pass');
});

test('position tolerance turns a large delta into a failure', () => {
  const {client, server} = snapshots({clientMatchId: 'match-1', serverActorX: 50});
  const result = compareClientToServer(client, server, {positionTolerance: 5});
  const actor = result.actors.find(row => row.actorKey === 'id:1');
  assert.equal(actor.status, 'fail');
  assert.equal(result.status, 'fail');
});

test('missing and authority-missing actors are reported explicitly', () => {
  const {client, server} = snapshots({clientMatchId: 'match-1'});
  server.actors.push({id: 2, accountId: 9, authoritativePosition: {x: 1, y: 1}});
  client.actors.push({id: 3, accountId: 8, observedPosition: {x: 2, y: 2}});
  const result = compareClientToServer(client, server);
  assert.equal(result.actors.find(row => row.actorKey === 'id:2').status, 'missing');
  assert.equal(result.actors.find(row => row.actorKey === 'id:3').status, 'authority-missing');
  assert.equal(result.status, 'incomplete');
});

test('predicted position is the compared value when present', () => {
  const {client, server} = snapshots({clientMatchId: 'match-1', serverActorX: 100});
  client.actors[0].predictedPosition = {x: 100, y: 10};
  const result = compareClientToServer(client, server);
  const actor = result.actors.find(row => row.actorKey === 'id:1');
  assert.deepEqual(actor.predicted, {x: 100, y: 10});
  assert.deepEqual(actor.compared, {x: 100, y: 10});
  assert.equal(actor.delta, 0);
});

test('stale capture age is reported when a max age is supplied', () => {
  const {client, server} = snapshots({clientMatchId: 'match-1'});
  const result = compareClientToServer(client, server, {maxAgeMs: 1});
  const actor = result.actors.find(row => row.actorKey === 'id:1');
  assert.equal(actor.status, 'stale');
  assert.equal(result.status, 'fail');
});
