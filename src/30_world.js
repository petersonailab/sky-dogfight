// ===================== world: open sky over the sea, spawns =====================
// No islands or mountains: just sky, clouds and the sea surface (y = 0) underneath (drawn by 12_sky.js and 13_clouds.js).
const WORLD = {
  B: 30000,          // combat boundary (square half size): the arena is 60 km × 60 km for every era
  CEIL: 7500, era: 'jet', mid: new V3(), axis: Math.PI,
  setEra(era) { this.era = era; },
  groundAt() { return 0; },
  // The arena is far larger than one fight, so every round has a place of its own (`mid`): other clouds, other distances to the edges. The
  // blue team comes from the direction `axis`, the red one from the opposite side. All worked out from the number of the round: the same for everybody in a room
  round(n) { const a = n * 2.39996, r = n > 1 ? 14000 * Math.sqrt((n * 0.618034) % 1) : 0; this.mid.set(Math.cos(a) * r, 0, Math.sin(a) * r); this.axis = Math.PI + (n - 1) * 1.9; },
  // Where to start, nose towards the fight. At the start of a round (no `fight`): on a ring around its place, as far from the enemies as possible,
  // which is about 15 km for two aircraft, just outside radar range. Later the fight is where the others are, wherever they have gone: join it about 14 km from the nearest enemy
  spawn(team, foes, fight) {
    const jet = this.era !== 'prop', L = this.B - 4000, D = jet ? 14000 : 10000, late = fight.length > 0, c = new V3().copy(this.mid); let best = null, bs = -1e9;
    if (late) { c.set(0, 0, 0); for (const o of fight) c.addS(o.pos, 1 / fight.length); }
    c.set(clamp(c.x, -L, L), 0, clamp(c.z, -L, L)); const n = Math.min(10, foes.length), R0 = (jet ? 7000 : 5700) + n * (team ? 120 : jet ? 500 : 350);   // (everybody for themselves: the more, the wider the ring)
    for (let k = 0; k < 40; k++) {
      const a = team ? this.axis + (team === 2 ? Math.PI : 0) + rnd(-0.7, 0.7) : rnd(0, TAU), r = late ? D * rnd(0.45, 1.1) : R0 * rnd(0.9, 1.15);
      const p = new V3(clamp(c.x + Math.cos(a) * r, -L, L), rnd(1500, 2500), clamp(c.z + Math.sin(a) * r, -L, L)); let d = 2 * D; for (const e of foes) d = Math.min(d, e.pos.dist(p));
      const score = late ? -Math.abs(d - D) - 0.25 * r : d; if (score > bs) { bs = score; best = p; }
    }
    const f = new V3(c.x - best.x, 0, c.z - best.z); if (f.len() < 1) f.set(0, 0, -1); f.norm();
    const yaw = rnd(-0.35, 0.35), cs = Math.cos(yaw), s = Math.sin(yaw);
    return { pos: best, q: new Q().lookDir(new V3(f.x * cs - f.z * s, 0, f.x * s + f.z * cs), new V3(0, 1, 0)) };
  },
};
