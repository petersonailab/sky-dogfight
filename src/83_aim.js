// ===================== flying with the mouse =====================
// The aircraft goes where the mouse points (Input.aimDir). Small corrections are made with rudder and elevator while the wings
// already start to bank; the further away the pointer, the more the wings go over and the stick comes back. The movement of the pointer
// itself counts, too: on an enemy that flies across, the nose stays on the pointer instead of trailing behind. Nothing here
// changes what an aircraft can do (its turn rates come from the table), only how directly it is asked for it. AI pilots use steerTo
const Aim = {
  was: new V3(), move: new V3(), sway: new V3(), on: false,   // the pointer at the last picture, how fast it moves (radians per second, as a vector), the same over a longer time for the wings
  f: new V3(), r: new V3(), u: new V3(), e: new V3(), m: new V3(), g: new V3(),
  reset() { this.on = false; this.move.set(0, 0, 0); this.sway.set(0, 0, 0); },
  // dir: where the pointer is, seen from the aircraft (unit vector)
  fly(pl, dir, c, dt) {
    const P = pl.perf, f = pl.fwd(this.f), r = pl.right(this.r), u = pl.up(this.u), e = this.e, m = this.m, lag = 1 / (P.resp * 1.05);
    const W = Math.max(0.05, pl.turnRate(pl.speed) * (pl.gScale || 1)), Y = P.yaw * clamp(pl.speed / P.vs, 0.35, 1);
    if (this.on && dt > 0) { m.subV(dir, this.was).scale(1 / dt); const l = m.len(); if (l > 3) m.scale(3 / l); this.move.lerp(m, 1 - Math.exp(-dt / 0.07)); this.sway.lerp(m, 1 - Math.exp(-dt / 0.7)); }
    this.was.copy(dir); this.on = true;
    // e: the way to go, as a rotation; m: the pointer's own movement as far as the nose can go along with it
    const co = clamp(f.dot(dir), -1, 1), off = Math.acos(co); e.copy(dir).addS(f, -co); const l = e.len(); if (l > 1e-6) e.scale(off / l); else e.set(0, 0, 0);
    const back = smooth(2.5, 2.9, off); if (back > 0) e.lerp(m.copy(u).scale(off), back);   // behind the tail every way is as good as another: straight up
    m.copy(this.move).addS(f, -this.move.dot(f)).scale(smooth(0.9, 0.3, off));
    // rudder and elevator: each takes the part of the way it can do, and slows down in time
    const wn = Math.min(9.5, 0.36 / dt), K = wn * wn * lag, lead = Math.max(0, 2 * wn * lag - 1) / K, mx = m.dot(r), my = m.dot(u);
    // the wings: they lean into the way to go, and are level when there is none. Down a little: the stick goes forward; far down: over on the back and pull
    const flat = Math.sqrt(Math.max(0, 1 - f.y * f.y)), far = Math.max(smooth(23 * DEG, 45 * DEG, off), smooth(0.4, 0.15, flat)), rest = 5 * DEG * smooth(0.1, 0.35, flat), g = this.g;
    if (flat > 1e-3) {
      const hx = -f.z / flat, hz = f.x / flat, vx = -hz * f.y, vy = hz * f.x - hx * f.z, vz = hx * f.y;   // to the right and up, seen by somebody with level wings
      const n = this.sway, h = (e.x * hx + e.z * hz) * 2.2 * smooth(4 * DEG, 14 * DEG, off) + (n.x * hx + n.z * hz) * smooth(0.9, 0.3, off), v = (e.x * vx + e.y * vy + e.z * vz) * 2.2 + m.x * vx + m.y * vy + m.z * vz, w = lerp(Math.max(0.35 * rest, rest + v * (v > 0 ? 1 : 0.5)), v + rest * (1 - far), far);
      g.set(hx * h + vx * w, vy * w, hz * h + vz * w);
    } else g.copy(e).scale(2.2);
    const turn = Math.atan2(g.dot(r), g.dot(u)); c.roll = Keys.bank(pl, turn, dt) * smooth(0, 3 * DEG, g.len());
    const full = lerp(1, Math.sqrt(Math.max(0.1, Math.cos(turn))), smooth(3 * DEG, 10 * DEG, off));   // (while the wings are still going over, no pulling away from the straight line)
    const x = K * (e.dot(r) - lead * (pl.rate.y - mx)) + mx, y = K * (e.dot(u) - lead * (pl.rate.x - my)) + my; c.yaw = clamp(x / Y, -1, 1); c.pitch = clamp(y / (y > 0 ? W : W * 0.7), -1, full);
    return off;
  },
};
