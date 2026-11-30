/** Comparison helpers for inspector snapshots. Comparisons expose missing or
 * stale observations explicitly and never choose a hidden tolerance. */

const finite = value => typeof value === 'number' && Number.isFinite(value);
const key = value => value == null ? null : String(value);
const position = actor => actor?.authoritativePosition || actor?.observedPosition || actor?.position || null;
const distance = (a, b) => a && b && finite(a.x) && finite(a.y) && finite(b.x) && finite(b.y)
  ? Math.hypot(a.x - b.x, a.y - b.y) : null;

function actorIndex(snapshot) {
  const result = new Map();
  for (const actor of snapshot?.actors ?? []) {
    const actorKey = actor?.id != null ? `id:${key(actor.id)}`
      : actor?.accountId != null ? `account:${key(actor.accountId)}` : null;
    if (actorKey) result.set(actorKey, actor);
  }
  return result;
}

function identityChecks(client, server) {
  const checks = [];
  const pairs = [['runId', client?.runId, server?.runId],
    ['room.id', client?.room?.id, server?.room?.id],
    ['match.id', client?.match?.id, server?.match?.id],
    ['match.sceneId', client?.match?.sceneId, server?.match?.sceneId],
    ['match.mapId', client?.match?.mapId, server?.match?.mapId]];
  for (const [field, left, right] of pairs) {
    if (left == null || right == null) {
      const fallback = field === 'match.id' && client?.match?.sceneId != null && client?.room?.id != null;
      checks.push({field, status: fallback ? 'fallback' : 'missing', left, right});
    } else checks.push({field, status: key(left) === key(right) ? 'pass' : 'fail', left, right});
  }
  return checks;
}

/** Compare a client observation to an authoritative server snapshot. */
export function compareClientToServer(client, server, {positionTolerance = null, maxAgeMs = null} = {}) {
  const checks = identityChecks(client, server);
  const clientActors = actorIndex(client), serverActors = actorIndex(server);
  const actors = [];
  for (const [actorKey, authority] of serverActors) {
    const observed = clientActors.get(actorKey);
    if (!observed) {
      actors.push({actorKey, status: 'missing', authoritative: position(authority), observed: null});
      continue;
    }
    if (authority.id != null && observed.id != null && key(authority.id) !== key(observed.id)) {
      actors.push({actorKey, status: 'identity-mismatch', authoritativeId: authority.id,
        observedId: observed.id, accountId: authority.accountId ?? observed.accountId});
      continue;
    }
    if (authority.accountId != null && observed.accountId != null
      && key(authority.accountId) !== key(observed.accountId)) {
      actors.push({actorKey, status: 'identity-mismatch', authoritativeAccountId: authority.accountId,
        observedAccountId: observed.accountId, id: authority.id ?? observed.id});
      continue;
    }
    const authoritative = position(authority), observedPosition = position(observed);
    const comparedPosition = observed.predictedPosition || observedPosition;
    const delta = distance(authoritative, comparedPosition);
    const stale = maxAgeMs != null && finite(observed.captureAgeMs) && observed.captureAgeMs > maxAgeMs;
    let status = stale ? 'stale' : delta == null ? 'unsupported'
      : positionTolerance == null ? 'measured' : delta <= positionTolerance ? 'pass' : 'fail';
    actors.push({actorKey, accountId: observed.accountId ?? authority.accountId,
      status, stateType: observed.stateType ?? 'unsupported', authoritative, observed: observedPosition,
      compared: comparedPosition,
      predicted: observed.predictedPosition ?? null, delta, tolerance: positionTolerance,
      captureAgeMs: observed.captureAgeMs ?? null});
  }
  for (const actorKey of clientActors.keys()) {
    if (!serverActors.has(actorKey)) actors.push({actorKey, status: 'authority-missing'});
  }
  const failures = checks.filter(check => ['fail', 'missing'].includes(check.status)).length
    + actors.filter(actor => ['fail', 'stale', 'identity-mismatch'].includes(actor.status)).length;
  const unsupported = checks.filter(check => ['unsupported', 'fallback'].includes(check.status)).length
    + actors.filter(actor => ['unsupported','missing','authority-missing'].includes(actor.status)).length;
  return {schemaVersion: 1, status: failures ? 'fail' : unsupported ? 'incomplete' : 'pass',
    checks, actors, failures, unsupported};
}

export const compareSnapshots = compareClientToServer;

