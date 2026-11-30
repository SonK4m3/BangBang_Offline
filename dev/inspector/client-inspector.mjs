/**
 * Read-only client runtime inspection helpers.
 *
 * The browser runner supplies an evaluator (normally CDP's Runtime.evaluate)
 * so this module does not open a debug endpoint or alter game state. The
 * allowlist below intentionally excludes usernames, credentials, raw packets,
 * cookies and renderer-only bulk state.
 */

export const CLIENT_SNAPSHOT_SCHEMA_VERSION = 1;

const finite = value => typeof value === 'number' && Number.isFinite(value);
const integer = value => Number.isInteger(value);
const point = value => value && finite(value.x) && finite(value.y)
  ? {x: value.x, y: value.y} : null;
const id = value => integer(value) || typeof value === 'string' ? value : null;

function actorSnapshot(actor, captureClock) {
  const observed = point(actor?.verifiedPosition) || point(actor?.position)
    || (finite(actor?.x) && finite(actor?.y) ? {x: actor.x, y: actor.y} : null);
  const predicted = point(actor?.predictedPosition);
  const motionPosition = actor?.motion?.predicted === true ? point(actor.motion.to) : null;
  const effectivePredicted = predicted || motionPosition;
  const stateType = effectivePredicted ? 'predicted' : observed ? 'observed' : 'unsupported';
  return {
    id: id(actor?.objectId),
    accountId: id(actor?.accountId),
    position: observed,
    observedPosition: observed,
    predictedPosition: effectivePredicted,
    stateType,
    hp: finite(actor?.hp) ? actor.hp : null,
    removed: actor?.removed === true,
    receivedAt: finite(actor?.verifiedPosition?.receivedAt) ? actor.verifiedPosition.receivedAt : null,
    captureAgeMs: finite(actor?.verifiedPosition?.receivedAt) && finite(captureClock)
      ? Math.max(0, captureClock - actor.verifiedPosition.receivedAt) : null,
  };
}

function roomSnapshot(room) {
  if (!room || typeof room !== 'object') return null;
  const seats = Array.isArray(room.seats) ? room.seats.map(seat => ({
    accountId: id(seat?.account_id ?? seat?.accountId),
    kind: typeof seat?.kind === 'string' ? seat.kind : null,
    camp: id(seat?.camp),
    ready: seat?.ready === true || seat?.ready === 1,
    battle: seat?.battle === true || seat?.battle === 1,
  })) : [];
  return {
    id: id(room.room_id ?? room.roomId),
    creatorAccountId: id(room.creator_account_id ?? room.creatorAccountId),
    mapId: id(room.map_id ?? room.mapId),
    roomType: typeof room.room_type === 'string' ? room.room_type : room.roomType ?? null,
    phase: typeof room.phase === 'string' ? room.phase : null,
    seats,
  };
}

/** Convert the detached value returned by bbM8.snapshot() to the inspector contract. */
export function inspectClientSnapshot(raw, {runId = null, capturedAt = new Date().toISOString(),
  monotonicMs = null} = {}) {
  const snapshot = raw && typeof raw === 'object' ? raw : {};
  const play = snapshot.play && typeof snapshot.play === 'object' ? snapshot.play : {};
  const combat = play.combat && typeof play.combat === 'object' ? play.combat : null;
  const capturedMs = finite(monotonicMs) ? monotonicMs : null;
  const actors = combat && combat.actors && typeof combat.actors === 'object'
    ? Object.values(combat.actors).filter(actor => actor && !actor.removed)
      .map(actor => actorSnapshot(actor, capturedMs))
    : [];
  const scene = play.scene && typeof play.scene === 'object' ? play.scene : null;
  const room = roomSnapshot(play.room || snapshot.multiplayer?.room);
  const errors = [];
  if (snapshot.phase === 'error') errors.push('client-runtime-error');
  if (play.error) errors.push('client-play-error');
  if (play.render?.phase === 'error') errors.push('client-render-error');
  const unsupported = [];
  if (!combat) unsupported.push('client.play.combat');
  if (!scene) unsupported.push('client.play.scene');
  if (!room) unsupported.push('client.play.room');
  return {
    schemaVersion: CLIENT_SNAPSHOT_SCHEMA_VERSION,
    runId,
    source: 'client',
    capturedAt,
    monotonicMs,
    runtime: {
      phase: typeof snapshot.phase === 'string' ? snapshot.phase : null,
      playPhase: typeof play.phase === 'string' ? play.phase : null,
      renderPhase: typeof play.render?.phase === 'string' ? play.render.phase : null,
      connectionStages: snapshot.stages && typeof snapshot.stages === 'object' ? {...snapshot.stages} : {},
      latencyMs: finite(snapshot.latencyMs) ? snapshot.latencyMs : null,
      reconnectAttempt: integer(snapshot.reconnectAttempt) ? snapshot.reconnectAttempt : null,
    },
    input: snapshot.input ?? null,
    identity: {accountId: id(snapshot.accountId), charUuid: null},
    room,
    match: {
      id: id(play.matchId ?? scene?.matchId ?? room?.matchId),
      sceneId: id(scene?.sceneId ?? combat?.sceneId),
      mapId: id(scene?.mapId ?? room?.mapId ?? combat?.mapId),
      status: typeof play.phase === 'string' ? play.phase : null,
    },
    actors,
    localPrediction: combat ? {
      selfAccountId: id(combat.selfAccountId ?? snapshot.accountId),
      selfObjectId: id(combat.selfObjectId),
      predictionSteps: integer(combat.diagnostics?.predictionSteps) ? combat.diagnostics.predictionSteps : null,
    } : null,
    runtimeErrors: errors,
    unsupported,
  };
}

/** Expression evaluated in an existing browser client. It returns no mutable references. */
export const CLIENT_SNAPSHOT_EXPRESSION = `(() => {
  const capturedAt = new Date().toISOString(), monotonicMs = performance.now();
  if (!globalThis.bbM8 || typeof globalThis.bbM8.snapshot !== 'function')
    return {capturedAt, monotonicMs, snapshot: {phase: 'unsupported'}};
  const s = globalThis.bbM8.snapshot(), p = s.play || {}, c = p.combat || null;
  const room = s.multiplayer?.room || p.room || null;
  const scene = p.scene || null;
  const actor = a => a && ({objectId: a.objectId, accountId: a.accountId,
    x: a.x, y: a.y, hp: a.hp, removed: a.removed === true,
    position: a.position, verifiedPosition: a.verifiedPosition,
    predictedPosition: a.predictedPosition,
    motion: a.motion && {predicted: a.motion.predicted, to: a.motion.to},
    lastSnapshotAt: a.verifiedPosition?.receivedAt});
  return {capturedAt, monotonicMs, snapshot: {
    phase: s.phase, accountId: s.accountId, stages: s.stages,
    input: s.view?.input && {active: s.view.input.active, selectedSlot: s.view.input.selectedSlot,
      direction: s.view.input.direction, heldFire: s.view.input.heldFire},
    latencyMs: s.latencyMs, reconnectAttempt: s.reconnectAttempt,
    play: {phase: p.phase, error: !!p.error,
      render: {phase: p.render?.phase},
      room: room && {room_id: room.room_id, roomId: room.roomId,
        creator_account_id: room.creator_account_id, creatorAccountId: room.creatorAccountId,
        map_id: room.map_id, mapId: room.mapId, room_type: room.room_type,
        roomType: room.roomType, phase: room.phase,
        match_id: room.match_id, matchId: room.matchId,
        seats: Array.isArray(room.seats) ? room.seats.map(seat => ({account_id: seat.account_id,
          accountId: seat.accountId, kind: seat.kind, camp: seat.camp,
          ready: seat.ready, battle: seat.battle})) : []},
      scene: scene && {sceneId: scene.sceneId, mapId: scene.mapId, matchId: scene.matchId},
      combat: c && {sceneId: c.sceneId, mapId: c.mapId, selfAccountId: c.selfAccountId,
        selfObjectId: c.selfObjectId, diagnostics: {predictionSteps: c.diagnostics?.predictionSteps},
        actors: Object.values(c.actors || {}).filter(a => a && !a.removed).slice(0, 128).map(actor)}}
  }};
})()`;

export async function captureClientSnapshot(evaluate, options = {}) {
  if (typeof evaluate !== 'function') throw new TypeError('An evaluator function is required');
  const envelope = await evaluate(CLIENT_SNAPSHOT_EXPRESSION);
  const raw = envelope?.snapshot ?? envelope;
  return inspectClientSnapshot(raw, {
    ...options,
    capturedAt: options.capturedAt ?? envelope?.capturedAt,
    monotonicMs: options.monotonicMs ?? envelope?.monotonicMs,
  });
}

