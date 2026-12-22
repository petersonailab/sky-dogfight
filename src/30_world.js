// ===================== world: open sky over the sea, spawns =====================
// No islands or mountains: just sky, clouds and the sea surface (y = 0) underneath (drawn by 12_sky.js and 13_clouds.js).
const WORLD = {
  B: 10000,          // combat boundary (square half size): the arena is 20 km × 20 km for every era
  CEIL: 7500,
  setEra() { this.B = 10000; },
  groundAt() { return 0; },
  // spawn: position on the edge ring facing the middle, far from enemies
  spawn(team, foes) {
    let best = null, bestScore = -1;
    for (let k = 0; k < 12; k++) {
      let ang;
      if (team === 1) ang = Math.PI + rnd(-0.7, 0.7); else if (team === 2) ang = rnd(-0.7, 0.7); else ang = rnd(0, TAU);
      const r = rnd(0.63, 0.82) * this.B;
      const p = new V3(Math.cos(ang) * r, rnd(1500, 2500), Math.sin(ang) * r);
      let score = 1e9; for (const e of foes) score = Math.min(score, e.pos.dist(p));
      if (score > bestScore) { bestScore = score; best = p; }
    }
    const yawOff = rnd(-0.35, 0.35);
    const f = new V3(-best.x, 0, -best.z).norm();
    const c = Math.cos(yawOff), s = Math.sin(yawOff);
    const fr = new V3(f.x * c - f.z * s, 0, f.x * s + f.z * c);
    return { pos: best, q: new Q().lookDir(fr, new V3(0, 1, 0)) };
  },
};
