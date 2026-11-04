const assert = require('assert');
const { RepTracker, angle } = require('../.pose-test/pose.js');
// Yon ko'rinishdagi tayoqcha odam: tizza burchagini (kneeDeg) beramiz, son va boldir 0.2 uzunlikda
function squatFrame(kneeDeg, torsoLeanDeg = 20, vis = 0.95) {
  const lm = Array.from({ length: 33 }, () => ({ x: 0.5, y: 0.5, visibility: 0.1 }));
  const an = { x: 0.5, y: 0.9 }, kn = { x: 0.5, y: 0.7 };
  const th = (180 - kneeDeg) * Math.PI / 180; // son tizzadan orqaga qarab egiladi
  const hip = { x: kn.x - 0.2 * Math.sin(th), y: kn.y - 0.2 * Math.cos(th) };
  const tl = torsoLeanDeg * Math.PI / 180;
  const sh = { x: hip.x + 0.3 * Math.sin(tl), y: hip.y - 0.3 * Math.cos(tl) };
  const el = { x: sh.x + 0.05, y: sh.y + 0.15 }, wr = { x: el.x + 0.1, y: el.y };
  [[11, sh], [13, el], [15, wr], [23, hip], [25, kn], [27, an]].forEach(([i, p]) => (lm[i] = { ...p, visibility: vis }));
  return lm;
}
function run(tr, seq, dt = 33) { let t = 0, last = null; const reps = []; for (const k of seq) { const r = tr.update(squatFrame(...(Array.isArray(k) ? k : [k])), (t += dt)); if (r.lastRep) reps.push(r.lastRep); last = r; } return { last, reps }; }
const ramp = (a, b, n) => Array.from({ length: n }, (_, i) => a + (b - a) * (i / (n - 1)));
const rep = (bottom, n = 30) => [...ramp(175, bottom, n), ...ramp(bottom, 175, n)];

// angle sanity
assert.ok(Math.abs(angle({ x: 0, y: 1 }, { x: 0, y: 0 }, { x: 1, y: 0 }) - 90) < 1e-6);

// 1) chuqur, sekin takrorlar -> hammasi yaxshi
let tr = new RepTracker('barbell_squat');
let r = run(tr, [...rep(85), ...rep(85), ...rep(85)]);
assert.strictEqual(tr.reps, 3); assert.strictEqual(tr.goodReps, 3, JSON.stringify(r.reps));

// 2) sayoz o'tirish -> go_deeper
tr = new RepTracker('barbell_squat');
r = run(tr, [...rep(115), ...rep(115)]);
assert.strictEqual(tr.reps, 2); assert.ok(r.reps.every((x) => x.issues.includes('go_deeper')));

// 3) juda tez takror -> too_fast
tr = new RepTracker('barbell_squat');
r = run(tr, [...rep(85, 10), ...Array(10).fill(175)]); // takror oxirida bir lahza tik turadi
assert.strictEqual(tr.reps, 1); assert.ok(r.reps[0].issues.includes('too_fast'));

// 4) gavda juda oldinga -> chest_up
tr = new RepTracker('barbell_squat');
r = run(tr, rep(85).map((k) => [k, 65]));
assert.ok(r.reps[0].issues.includes('chest_up'), JSON.stringify(r.reps));

// 5) ko'rinmasa -> not_visible, sanalmaydi
tr = new RepTracker('barbell_squat');
const hidden = tr.update(squatFrame(90, 20, 0.2), 10);
assert.strictEqual(hidden.visible, false); assert.strictEqual(hidden.cue, 'not_visible'); assert.strictEqual(tr.reps, 0);

// 6) chegarada titrash ikki marta sanalmaydi (gisterezis)
tr = new RepTracker('barbell_squat');
run(tr, [...ramp(175, 128, 20), ...Array.from({ length: 40 }, (_, i) => 128 + (i % 2 ? 6 : -6)), ...ramp(128, 175, 20)]);
assert.ok(tr.reps <= 1, 'jitter double count: ' + tr.reps);

console.log('pose logic: all checks passed');

// 7) sekin qurilma (5 kadr/s) — takrorlar baribir sanaladi
{
  const tr7 = new RepTracker('barbell_squat');
  run(tr7, [...rep(85, 6), ...rep(85, 6), ...rep(85, 6)], 200);
  assert.strictEqual(tr7.reps, 3, 'slow fps reps ' + tr7.reps);
  console.log('slow-fps check passed');
}
