// ===================== world: open sky over the sea, where everybody starts =====================
// No islands or mountains: just sky, clouds and the sea surface (y = 0) underneath (drawn by 12_sky.js and 13_clouds.js).
// Thin air high up (the user, 2027-01-02): from `from` metres on every aircraft is `k` times as fast as in its table, which holds for the air below; the change is
// spread over the last `soft` metres, so that nobody who flies right at the border is pulled to and fro. Above `top` the air gets too thin and the speed falls off again
const HIGH = { from: 3500, soft: 100, k: 1.4, top: 7000, at(y) { return 1 + (this.k - 1) * clamp((y - this.from) / this.soft + 1, 0, 1); }, thin(y) { return y > this.top ? clamp(1 - (y - this.top) / 6000, 0.55, 1) : 1; } };

const WORLD = {
  B: 30000,          // combat boundary (square half size): the arena is 60 km × 60 km for every era
  GATE: 27500,       // everybody starts on a square this far from the middle, so two sides are 55 km apart (the user, 2027-01-02) …
  ALT: 2000,         // … and at this height
  era: 'jet', axis: 0,
  setEra(era) { this.era = era; },
  groundAt() { return 0; },
  // The blue team comes from the side `axis` (0 … 3 quarter turns), the red one from the opposite side; another side every round. Worked out from the
  // number of the round: the same for everybody in a room
  round(n) { this.axis = (n + 1 + Math.floor((n - 1) / 4)) % 4; },
  // a point of the square: `d` metres along it, from the middle of the side `axis`
  rim(d) {
    const A = this.GATE, s = ((d / (2 * A) + 0.5) % 4 + 4) % 4, i = Math.floor(s), t = (s - i - 0.5) * 2 * A, a = (this.axis + i) * Math.PI / 2, c = Math.round(Math.cos(a)), n = Math.round(Math.sin(a));
    return new V3(c * A - n * t, this.ALT, n * A + c * t);
  },
  // the beginning of a round: place number i of n. Teams: side by side on their own side. Everybody for themselves: two aircraft face each other, three or four have a corner
  // each (so nobody has an enemy nearer than 55 km), more are spread evenly along the square, turned so that the nearest two are as far apart as they can be
  place(team, i, n) {
    const A = this.GATE; if (team) return this.rim((team === 2 ? 4 * A : 0) + (i - (n - 1) / 2) * 1500); if (n < 3) return this.rim(i * 4 * A);
    const m = Math.max(4, n), step = 8 * A / m; if (this.evenN !== m) { let bs = 0; this.evenN = m; for (let k = 0; k < 24; k++) { const o = k / 24 * step, P = Array.from({ length: m }, (_, j) => this.rim(o + j * step)), d = Math.min(...P.map((p, j) => p.dist(P[(j + 1) % m]))); if (d > bs + 1) { bs = d; this.even = o; } } }
    return this.rim(this.even + i * step);
  },
  // Later in a round (shot down, joined, another aircraft): again on the square, teams on their own side, as far from the enemies as it goes (55 km is enough) and not
  // on top of a friend
  back(team, foes, friends = []) {
    const A = this.GATE; let best = null, bs = -1e9;
    for (let k = 0; k < 56; k++) {
      const s = team ? rnd(-0.8, 0.8) * A : (k + Math.random()) / 56 * 8 * A, p = this.rim((team === 2 ? 4 * A : 0) + s); let d = 2 * A; for (const e of foes) d = Math.min(d, Math.hypot(e.pos.x - p.x, e.pos.z - p.z));
      const score = d - (team ? 0.1 * Math.abs(s) : 0) - (friends.some(o => o.pos.dist(p) < 1200) ? A : 0); if (score > bs) { bs = score; best = p; }
    }
    return best;
  },
  // the nose points to the middle of the arena, or straight to the other side
  facing(p, team) { const f = new V3(-p.x, 0, -p.z); if (team) { const a = (this.axis + (team === 2 ? 2 : 0)) * Math.PI / 2; f.set(-Math.cos(a), 0, -Math.sin(a)); } return new Q().lookDir(f.norm(), new V3(0, 1, 0)); },
};
