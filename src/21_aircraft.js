// ===================== aircraft: data + procedural models =====================
// Design space: z runs from the nose (0) toward the tail (+), x to the right, y up.
// After building, everything is shifted so the model's local forward is -Z.

// ---------- missiles ----------
// Damage, lock range, lock time and lock cones: arcade figures (first table the user supplied; every radar missile locks at
// 11.5 km, every short-range IR missile at 5 km). Everything else follows the user's second table (War Thunder values):
//   mach   top speed; accT: s from launch speed to top speed (burn time of the first motor stage)
//   g      overload, turned into a fixed turn rate: 30 G (AIM-9M) = 15 degrees per second, the others in proportion
//   prox   m from the skin of the aircraft at which it goes off; far: km it can fly at most
//   fov    view of an infrared seeker; the cone to START a lock (fov0, half-angle) is twice that
//   gim    how far the seeker can look to the side: the limit of the helmet sight
//   decoy  chance that one set of flares draws it away (from the kind of flare protection in the table; radar missiles 50 %)
// fov1: while locking / locked the target has to stay inside this cone. lockTr: [km, s, km, s] - lock time that grows with range.
const LOCK_RAD = 11.5, LOCK_IR_SHORT = 5.0;
// The user wants every missile extremely agile and fast. The figures in the table below still decide which one is better at
// what; this lifts all of them: top speed + mach, turn rate = turn + turnK x table, seconds to top speed = acc + accK x table.
const MSL_HOT = { mach: 3, turn: 70, turnK: 2.5, acc: 0.6, accK: 0.05 };
const MISSILES = {
  aim120: { name: 'AIM-120C-5 AMRAAM', short: 'AIM-120', type: 'rad', cls: '中程', lock: LOCK_RAD, dmg: 140, lockT: 1.5, fov0: 6, fov1: 23, mach: 4.4, g: 35, accT: 7.75, prox: 12, gim: 55, far: 120, shape: 'rad' },
  aim9m: { name: 'AIM-9M Sidewinder', short: 'AIM-9M', type: 'ir', cls: '近程', lock: LOCK_IR_SHORT, dmg: 132, lockT: 1.3, fov: 3.6, fov1: 15, mach: 2.5, g: 30, accT: 5.3, prox: 5, gim: 45, far: 18, decoy: 0.55, thin: true, shape: 'ir' },
  aim54: { name: 'AIM-54C Phoenix', short: 'AIM-54', type: 'rad', cls: '遠程', lock: LOCK_RAD, dmg: 180, lockT: 1.5, fov0: 5, fov1: 34, mach: 5.7, g: 25, accT: 27.8, prox: 17, gim: 60, far: 185, shape: 'big' },
  // not in the second table: all of its figures are the first ones (blast: m from the middle of the aircraft)
  meteor: { name: 'Meteor', short: 'METEOR', type: 'rad', cls: '遠程', lock: LOCK_RAD, dmg: 180, lockT: 1.5, fov0: 6, fov1: 35, spd: 5400, turn: 15, accT: 1.0, blast: 20, gim: 70, shape: 'rad' },
  irist: { name: 'IRIS-T', short: 'IRIS-T', type: 'ir', cls: '近程', lock: LOCK_IR_SHORT, dmg: 131, lockT: 1.3, fov: 5, fov1: 15, mach: 3, g: 50, accT: 5, prox: 6, gim: 90, far: 25, decoy: 0.3, shape: 'ir' },
  r27r: { name: 'R-27R Alamo', short: 'R-27R', type: 'rad', cls: '中程', lock: LOCK_RAD, dmg: 149, lockT: 1.0, fov0: 5, fov1: 10, mach: 3.5, g: 35, accT: 6, prox: 8, gim: 55, far: 55, shape: 'rad' },
  r73: { name: 'R-73 Archer', short: 'R-73', type: 'ir', cls: '近程', lock: LOCK_IR_SHORT, dmg: 132, lockT: 1.3, fov: 4.5, fov1: 15, mach: 2.5, g: 60, accT: 4.8, prox: 6, gim: 75, far: 25, decoy: 0.55, shape: 'ir' },
  s530d: { name: 'Super 530D', short: 'S530D', type: 'rad', cls: '中程', lock: LOCK_RAD, dmg: 167, lockT: 0.6, fov0: 7, fov1: 7, mach: 5, g: 30, accT: 2, prox: 8, gim: 55, far: 40, shape: 'rad' },
  magic: { name: 'R.550 Magic 2', short: 'MAGIC', type: 'ir', cls: '近程', lock: LOCK_IR_SHORT, dmg: 140, lockT: 1.3, fov: 2.4, fov1: 15, mach: 3, g: 35, accT: 2, prox: 8, gim: 45, far: 18, decoy: 0.55, shape: 'ir' },
  micair: { name: 'MICA IR', short: 'MICA IR', type: 'ir', cls: '中程', lock: 11.5, dmg: 152, lockT: 1.1, lockTr: [2, 1.1, 7, 2.0], fov: 5, fov1: 20, mach: 4.5, g: 50, accT: 3.5, prox: 12, gim: 60, far: 60, decoy: 0.3, shape: 'rad' },
  r77: { name: 'R-77 Adder', short: 'R-77', type: 'rad', cls: '中程', lock: LOCK_RAD, dmg: 140, lockT: 1.6, fov0: 5, fov1: 20, mach: 4, g: 50, accT: 6, prox: 10, gim: 55, far: 80, shape: 'rad' },
  aim7: { name: 'AIM-7M Sparrow', short: 'AIM-7', type: 'rad', cls: '中程', lock: LOCK_RAD, dmg: 162, lockT: 1.0, fov0: 4, fov1: 9, mach: 4, g: 25, accT: 4.5, prox: 8, gim: 60, far: 70, shape: 'rad' },
  // the F-15's Sidewinders do less damage than the F-16's
  aim9m15: { name: 'AIM-9M Sidewinder', short: 'AIM-9M', type: 'ir', cls: '近程', lock: LOCK_IR_SHORT, dmg: 121, lockT: 1.3, fov: 3.6, fov1: 15, mach: 2.5, g: 30, accT: 5.3, prox: 5, gim: 45, far: 18, decoy: 0.55, thin: true, shape: 'ir' },
  // MiG-21 weapons: damage and lock times are estimates (no figures were supplied for them)
  r3r: { name: 'R-3R', short: 'R-3R', type: 'rad', cls: '中程', lock: LOCK_RAD, dmg: 125, lockT: 1.2, fov0: 5, fov1: 9, mach: 1.7, g: 11, accT: 2.2, prox: 5, gim: 30, far: 11, shape: 'rad', est: true },
  r60: { name: 'R-60M', short: 'R-60', type: 'ir', cls: '近程', lock: LOCK_IR_SHORT, dmg: 118, lockT: 1.2, fov: 5, fov1: 15, mach: 2.5, g: 30, accT: 3, prox: 3, gim: 45, far: 16, decoy: 0.85, shape: 'ir', est: true },
};
for (const id in MISSILES) {
  const m = MISSILES[id];
  m.id = id; if (!m.mach) m.mach = m.spd / 1224; if (m.g) m.turn = m.g * 0.5;
  m.mach += MSL_HOT.mach; m.spd = Math.round(m.mach * 1224); m.turn = Math.round(MSL_HOT.turn + MSL_HOT.turnK * m.turn); m.accT = MSL_HOT.acc + MSL_HOT.accK * m.accT; if (m.fov) m.fov0 = m.fov * 2; if (!m.decoy) m.decoy = 0.5;
  m.v = m.spd / 3.6; m.range = m.lock * 1000; m.turnR = m.turn * DEG; m.fov0R = m.fov0 * DEG; m.fov1R = m.fov1 * DEG; m.gimR = m.gim * DEG;
  m.life = m.range / m.v * 1.6 + m.accT + 2.5;
}
// seconds a missile takes for `dist` metres: steady acceleration to its top speed, then constant speed
function flightTime(M, v0, dist) {
  const a = Math.max(1, (M.v - v0) / M.accT), s = (v0 + M.v) / 2 * M.accT;
  return dist <= s ? (Math.sqrt(v0 * v0 + 2 * a * dist) - v0) / a : M.accT + (dist - s) / M.v;
}
// seconds to lock a target `dist` metres away
function lockTime(m, dist) {
  const L = m.lockTr;
  if (!L) return m.lockT;
  return lerp(L[1], L[3], clamp((dist / 1000 - L[0]) / (L[2] - L[0]), 0, 1));
}

const AC_DEFS = [
  {
    id: 'f16', era: 'jet', name: 'F-16V 毒蛇', en: 'F-16V VIPER', country: '美國', first: 1974, len: 15.06, span: 9.96, cg: 7.3, hitL: 15.65,
    gun: 'M61A1 20 mm 機砲', note: '單發動機輕型戰機，腹部進氣口加無框泡型座艙罩，塗裝是台灣空軍新的 6728 號機，背上有適形油箱。最佳轉向速率 41°/秒、滾轉 240°/秒，近距纏鬥最靈活。',
    // the greys of the detailed model: dark on the back and the wings, light in front, below and on the fin; pale low-visibility insignia
    paint: { pattern: 0, top: '#5a636c', bot: '#9da3a7', c2: '#5a636c', c3: '#535c65', scale: 0.3, rad: '#9fa5a9', radZ: 4.2, glass: '#3a444a', metal: 0.05, gloss: 0.3, vivid: 1, marks: [{ wing: [3.15, 9.4, 0.36] }, { side: [11.415, 0.435, 0.195] }], markCol: '#123fb0', markCol2: '#ffffff' },
    st: { hp: 174, vab: 1388, vmax: 826, vtab: 679, vt: 528, vc: 738, vr: 144, vs: 234, vcl: 416, aab: 57, acc: 34, wb: 41, wh: 15, roll: 240, resp: 8,
      abFuel: 14.4, abRegen: 12.0, flareCd: 1.5, flareDur: 1.6, detect: 3.0, radar: 12, scan: 33, gunRate: 16, gunDmg: 10, ammo: 510 },
    loadout: [['aim120', 4], ['aim9m', 2]],
    build(a) {
      // after the hi-detail model (same origin): bubble canopy, conformal fuel tanks on the shoulders, wide intake below, strakes running into the wing,
      // shelves with the tailplanes beside the engine, long fairing with the brake parachute at the foot of the fin
      a.body([
        { z: 0, w: 0.03, h: 0.03, y: -0.28 }, { z: 0.3, w: 0.156, h: 0.12, y: -0.25 }, { z: 0.7, w: 0.287, h: 0.208, y: -0.203 }, { z: 1.2, w: 0.4, h: 0.295, hb: 0.275, y: -0.148 }, { z: 1.8, w: 0.497, h: 0.4, hb: 0.3, y: -0.103 },
        { z: 2.5, w: 0.565, h: 0.47, hb: 0.3, y: -0.065 }, { z: 3.3, w: 0.62, h: 0.57, hb: 0.29, y: -0.043 }, { z: 4.4, w: 0.7, h: 0.74, hb: 0.3, y: -0.01 }, { z: 5.2, w: 0.86, h: 0.82, hb: 0.3, y: 0.018, n: 2.1 }, { z: 5.75, w: 1.05, h: 0.84, hb: 0.3, y: 0.034, n: 2.4 },
        { z: 6.4, w: 1.17, h: 0.75, hb: 0.3, y: 0.06, n: 2.8 }, { z: 7.3, w: 1.2, h: 0.66, hb: 0.3, y: 0.115, n: 3 }, { z: 8.6, w: 1.14, h: 0.6, hb: 0.36, y: 0.164, n: 3 }, { z: 9.9, w: 1.0, h: 0.63, hb: 0.5, y: 0.14, n: 2.7 }, { z: 10.9, w: 0.86, h: 0.67, hb: 0.7, y: 0.1, n: 2.3 },
        { z: 11.6, w: 0.78, h: 0.67, hb: 0.76, y: 0.086 }, { z: 12.4, w: 0.72, h: 0.655, hb: 0.7, y: 0.086 }, { z: 13.15, w: 0.6, h: 0.6, y: 0.09 },
      ], { cap1: false });
      a.loft([{ z: 4.15, w: 0.73, h: 0.27, y: -0.62, n: 2.8 }, { z: 5.2, w: 0.74, h: 0.5, hb: 0.275, y: -0.62, n: 2.8 }, { z: 7, w: 0.74, h: 0.5, hb: 0.265, y: -0.61, n: 2.7 }, { z: 9.4, w: 0.75, h: 0.6, hb: 0.21, y: -0.557, n: 2.5 }, { z: 11.3, w: 0.7, h: 0.6, hb: 0.14, y: -0.54, n: 2.2 }], { cap0: false, seg: 20 });
      a.face([0, -0.62, 4.25], 0.69, 0.235, 2.8);
      a.loft([{ z: 8.95, w: 0.03, h: 0.03, y: 0.73 }, { z: 9.75, w: 0.12, h: 0.18, y: 0.73 }, { z: 11.1, w: 0.17, h: 0.47, hb: 0.1, y: 0.8 }, { z: 13, w: 0.18, h: 0.3, hb: 0.28, y: 0.97 }, { z: 14.15, w: 0.14, h: 0.23, hb: 0.2, y: 1.035 }], { seg: 14 });
      for (const s of [1, -1]) a.loft([{ z: 10.1, w: 0.2, h: 0.05, y: 0.16, n: 3 }, { z: 11.2, w: 0.32, h: 0.12, y: 0.11, n: 4 }, { z: 13, w: 0.3, h: 0.1, y: 0.095, n: 4 }, { z: 13.95, w: 0.2, h: 0.02, y: 0.086, n: 4 }], { x: 0.78 * s, seg: 14 });
      a.wing([[0.5, 2.7, 9, 0.08], [0.68, 3.2, 9, 0.09], [0.85, 4.3, 9, 0.1], [1.06, 5.3, 9, 0.11], [1.27, 6.0, 9, 0.12], [1.4, 6.6, 9, 0.12]], { y: -0.02, dih: 4 });
      a.wing([[1.0, 6.4, 10.55, 0.155], [1.39, 6.7, 10.55, 0.155], [4.66, 9.42, 10.55, 0.045]], { y: 0.09 });
      const sR = a.bone('stab', [1.3, 0.05, 12.55], [1, 0, 0], 1), sL = a.bone('stab', [-1.3, 0.05, 12.55], [1, 0, 0], -1);
      a.wing([[1.1, 11.7, 14.13, 0.08], [2.5, 12.88, 14.13, 0.04], [2.91, 13.22, 13.92, 0.03]], { y: 0.079, dih: -10, bones: [sR, sL] });
      a.fin([[0, 10.56, 13.26, 0.12], [2.455, 13.16, 14.41, 0.045]], { y: 0.766, accentFrom: 2.274 });
      a.mat(MAT.ACCENT); a.b.loft([{ z: 13.3, w: 0.015, h: 0.05, y: 3.3 }, { z: 13.8, w: 0.045, h: 0.075, y: 3.31 }, { z: 14.53, w: 0.036, h: 0.065, y: 3.31 }], { seg: 10 }); a.mat(MAT.PAINT);
      a.fin([[0, 10.02, 11.45, 0.05], [-0.77, 10.44, 11.25, 0.03]], { x: 0.45, y: -0.5, cant: -12, twin: true });
      a.nozzle(0, 0.092, 13.3, 0.585, 0.43, 0.75);
      a.canopy(4.0, 0.52, 0.41, 0.64, 1.7);
      a.gun(-0.73, 0.18, 4.6);
      a.rail(4.745, 0.068, 8.09, 10.67); a.rail(-4.745, 0.068, 8.09, 10.67);
      // AIM-120 under the wings and on the wing tips, AIM-9 between them, on tall pylons (same stations as the hi-detail model)
      for (const s of [1, -1]) { a.b.box([3.05 * s, -0.17, 9.25], 0.09, 0.5, 2.1); a.b.box([3.99 * s, -0.1, 9.45], 0.05, 0.42, 2.2); }
      for (const [x, y, z, k] of [[3.05, -0.518, 7.075, 'rad'], [4.9375, 0.068, 7.145, 'rad'], [3.99, -0.358, 7.9, 'ir']]) { a.missile(-x, y, z, k); a.missile(x, y, z, k); }
      a.tip(4.83, 0.06, 10.5); a.tip(-4.83, 0.06, 10.5);
    },
  },
  {
    id: 'f22', era: 'jet', name: 'F-22A 猛禽', en: 'F-22A RAPTOR', country: '美國', first: 1997, len: 18.92, span: 13.56,
    gun: 'M61A2 20 mm 機砲', note: '匿蹤戰機，飛彈全部收在機身裡：機腹左右兩間主彈艙放 6 枚中程彈，進氣道兩側的側彈艙各放 1 枚響尾蛇，發射時艙門才打開。不開後燃器也能飛到 1,361 km/h（超音速巡航）。',
    // the two greys of the detailed model (c3 has the largest share)
    paint: { pattern: 1, top: '#74787b', bot: '#807e7a', c2: '#5c6064', c3: '#878b8d', scale: 0.3, glass: '#8a6a2c', metal: 0.12, gloss: 0.3 },
    st: { hp: 297, vab: 1510, vmax: 1361, vtab: 742, vt: 498, vc: 810, vr: 144, vs: 288, vcl: 603, aab: 47, acc: 28, wb: 40, wh: 16, roll: 180, resp: 6,
      abFuel: 18.0, abRegen: 14.4, flareCd: 1.5, flareDur: 1.6, detect: 3.0, radar: 12, scan: 33, gunRate: 16, gunDmg: 10, ammo: 480 },
    loadout: [['aim120', 6], ['aim9m', 2]], bays: true,   // missiles inside (see BAY in 50_plane.js)
    build(a) {
      a.body([
        { z: 0, w: 0.04, h: 0.03, y: 0 }, { z: 0.8, w: 0.3, h: 0.2, hb: 0.18, ch: 0.95 }, { z: 2.0, w: 0.62, h: 0.4, hb: 0.32, ch: 0.95 },
        { z: 3.4, w: 0.86, h: 0.55, hb: 0.42, ch: 0.9 }, { z: 5.0, w: 1.05, h: 0.62, hb: 0.5, ch: 0.85 },
        { z: 6.6, w: 1.62, h: 0.62, hb: 0.62, ch: 0.85, n: 2.2 }, { z: 8.6, w: 2.12, h: 0.62, hb: 0.66, ch: 0.8, n: 2.6 },
        { z: 11.5, w: 2.18, h: 0.62, hb: 0.6, ch: 0.8, n: 2.8 }, { z: 14.5, w: 1.98, h: 0.55, hb: 0.5, ch: 0.8, n: 3 },
        { z: 16.0, w: 1.62, h: 0.45, hb: 0.4, ch: 0.75, n: 3.2 },
      ], { seg: 24 });
      for (const s of [1, -1]) {
        a.loft([{ z: 5.5, w: 0.46, h: 0.48, hb: 0.46, y: -0.18, n: 1.6 }, { z: 7.0, w: 0.56, h: 0.55, y: -0.15, n: 1.8 }, { z: 9.8, w: 0.5, h: 0.5, y: -0.1, n: 2 }], { x: 1.3 * s, cap0: false, seg: 12 });
        a.face([1.3 * s, -0.18, 5.58], 0.4, 0.4, 1.6);
        // tail booms beside the nozzles, carrying the stabilators
        a.loft([{ z: 14.8, w: 0.18, h: 0.35, hb: 0.35, y: 0.05 }, { z: 17.0, w: 0.16, h: 0.2, hb: 0.2, y: 0.22 }, { z: 17.64, w: 0.1, h: 0.08, hb: 0.08, y: 0.28 }], { x: 1.38 * s, seg: 10 });
      }
      a.wing([[1.9, 8.06, 15.0, 0.42], [2.8, 8.9, 15.66, 0.36], [6.05, 11.91, 14.57, 0.1], [6.87, 12.66, 13.86, 0.06]], { y: 0.2, dih: -3 });
      const sR = a.bone('stab', [2.0, 0.2, 16.2], [1, 0, 0], 1), sL = a.bone('stab', [-2.0, 0.2, 16.2], [1, 0, 0], -1);
      a.wing([[1.5, 15.65, 17.6, 0.2], [2.0, 15.15, 18.15, 0.24], [2.88, 15.85, 18.92, 0.18], [4.55, 17.2, 18.38, 0.06]], { y: 0.2, dih: -1.5, bones: [sR, sL] });
      a.fin([[0, 12.82, 17.1, 0.16], [3.28, 14.25, 15.49, 0.08]], { x: 1.36, y: 0.24, cant: 28, twin: true, accentFrom: 2.7 });
      // flat 2-D nozzles ending well ahead of the stabilator tips
      for (const s of [1, -1]) { a.mat(MAT.DARK); a.b.box([0.7 * s, 0.125, 16.1], 1.0, 0.52, 1.0); a.mat(MAT.BLACK); a.b.disc([0.7 * s, 0.125, 16.62], 0.42, 0.1, [0, 0, 1]); a.mat(MAT.PAINT); a.flame(0.7 * s, 0.125, 16.62, 0.24, 1.7, 0.6); }
      a.canopy(4.0, 0.55, 0.5, 0.55, 2.0);
      a.gun(1.65, 0.25, 8.2);
      for (const [x, z] of [[0.32, 8.82], [0.6, 8.47], [0.88, 8.82]]) a.meta.pylR.push([-x, -0.45, z], [x, -0.45, z]); a.meta.pylI.push([-1.385, -0.35, 8.66], [1.385, -0.35, 8.66]);   // inside the bays
      a.tip(6.87, -0.06, 13.62); a.tip(-6.87, -0.06, 13.62);
    },
  },
  {
    id: 'f15', era: 'jet', name: 'F-15EX 鷹 II', en: 'F-15EX EAGLE II', country: '美國', first: 2021, len: 19.43, span: 13.05,
    gun: 'M61A1 20 mm 機砲（加特林）', note: '鷹式戰機家族最新的一型：雙座、雙發，機身兩側貼著適形油箱。極速 1,552 km/h 全場最快、生命值 296；加特林機砲要先轉 0.8 秒才全速，射速每秒 60 發。',
    // two greys in large patches, like the detailed model
    paint: { pattern: 1, top: '#80868a', bot: '#83898c', c2: '#5a6671', c3: '#7d8387', scale: 0.24, rad: '#69717a', radZ: 1.55, glass: '#6e5a36', metal: 0.06, gloss: 0.32 },
    // M61A1: 60 rounds/s, 511 damage/s, spins up in 0.8 s; overheats after 5.98 s of fire, cools 16 %/s, 6.25 s to recover
    st: { hp: 296, vab: 1552, vmax: 987, vtab: 797, vt: 513, vc: 882, vr: 216, vs: 288, vcl: 620, aab: 49, acc: 30, wb: 36, wh: 15, roll: 190, resp: 6,
      abFuel: 18.4, abRegen: 14.4, flareCd: 1.5, flareDur: 1.6, detect: 3.0, radar: 12, scan: 33,
      gunRate: 60, gunDmg: 511 / 60 / 1.35, bullet: 1550, spread: 1.0, spin: 0.8, heat: { t: 5.98, cool: 0.16, lock: 6.25 } },
    loadout: [['aim7', 6], ['aim9m15', 4]],
    build(a) {
      // after the hi-detail model: long nose and two-seat canopy with a hump behind it, box intakes with the ramp
      // forward, flat-bottomed conformal tanks out to the wing roots, engines side by side, tail booms carrying the
      // twin fins and the dog-toothed stabilators, cropped-delta wing with 45° leading edge
      a.body([
        { z: 0, w: 0.03, h: 0.03, y: -0.33 }, { z: 0.6, w: 0.24, h: 0.24, y: -0.28 }, { z: 1.1, w: 0.36, h: 0.36, y: -0.235 },
        { z: 1.6, w: 0.46, h: 0.47, y: -0.18 }, { z: 2.1, w: 0.53, h: 0.55, y: -0.125 }, { z: 2.6, w: 0.59, h: 0.62, y: -0.055 },
        { z: 3.1, w: 0.62, h: 0.66, hb: 0.68, y: 0.02 }, { z: 5.1, w: 0.61, h: 0.7, hb: 0.69, y: 0.02, n: 2.2 }, { z: 7.6, w: 0.6, h: 0.8, hb: 0.81, y: 0.1, n: 2.4 },
        { z: 9.6, w: 0.6, h: 0.38, hb: 0.79, y: 0.07, n: 2.6 }, { z: 12.6, w: 0.6, h: 0.42, hb: 0.79, y: -0.05, n: 2.6 }, { z: 15.1, w: 0.55, h: 0.4, hb: 0.72, y: -0.1, n: 2.4 },
        { z: 16.6, w: 0.32, h: 0.2, hb: 0.42, y: -0.1 }, { z: 17.3, w: 0.08, h: 0.06, y: -0.05 },
      ]);
      a.loft([{ z: 6.9, w: 0.42, h: 0.4, y: 0.9 }, { z: 7.6, w: 0.36, h: 0.36, y: 0.8 }, { z: 8.6, w: 0.3, h: 0.27, y: 0.7 }, { z: 9.6, w: 0.24, h: 0.2, y: 0.6 },
        { z: 10.2, w: 0.14, h: 0.06, y: 0.42 }], { seg: 14 });
      for (const s of [1, -1]) {
        const side = st => st.map(p => Object.assign({}, p, { x: p.x * s }));
        // box intake trunks merging into the conformal tanks, then the tail booms
        a.loft(side([{ z: 6.1, x: 1.07, w: 0.45, h: 0.3, y: 0.3, n: 6 }, { z: 6.8, x: 1.1, w: 0.48, h: 0.56, y: 0.06, n: 6 }, { z: 7.6, x: 1.17, w: 0.55, h: 0.74, y: -0.11, n: 6 }, { z: 9.1, x: 1.32, w: 0.7, h: 0.68, y: -0.17, n: 6 },
          { z: 12.1, x: 1.32, w: 0.7, h: 0.61, y: -0.25, n: 6 }, { z: 15.1, x: 1.32, w: 0.7, h: 0.58, y: -0.26, n: 5 }, { z: 16.1, x: 1.42, w: 0.53, h: 0.47, y: -0.23, n: 4 },
          { z: 16.9, x: 1.72, w: 0.2, h: 0.24, y: -0.2, n: 4 }, { z: 19.0, x: 1.78, w: 0.13, h: 0.14, y: -0.2, n: 4 }]), { cap0: false, seg: 16 });
        a.face([1.07 * s, 0.3, 6.18], 0.41, 0.26, 6);
        a.b.box([1.07 * s, 0.6, 5.95], 0.9, 0.05, 0.5);   // intake ramp, ahead of the raked opening
        // engines and nozzles
        a.loft(side([{ z: 10.6, x: 0.58, w: 0.55, h: 0.55, y: -0.25 }, { z: 14.6, x: 0.6, w: 0.62, h: 0.62, y: -0.19 }, { z: 16.1, x: 0.65, w: 0.57, h: 0.57, y: -0.09 },
          { z: 17.1, x: 0.709, w: 0.47, h: 0.47, y: -0.118 }]), { seg: 18 });
        a.nozzle(0.709 * s, -0.118, 17.1, 0.47, 0.37, 0.667);
        // wing pylon with its side rails, fin-tip pod
        a.b.box([2.8 * s, -0.12, 11.77], 0.12, 0.62, 3.26); a.b.box([2.8 * s, -0.12, 11.06], 0.72, 0.07, 1.42);
        a.mat(MAT.ACCENT); a.b.cyl([1.7 * s, 3.38, 16.77], [1.7 * s, 3.38, 18.37], 0.045, 0.04, { seg: 8, cap0: true, cap1: true }); a.mat(MAT.PAINT);
      }
      a.wing([[1.7, 8.55, 14.98, 0.14], [4.0, 11.22, 14.94, 0.1], [5.6, 12.82, 15.3, 0.08], [6.2, 13.42, 14.69, 0.07], [6.52, 13.81, 14.2, 0.05]], { y: 0.25, dih: -0.7 });
      const sR = a.bone('stab', [1.84, -0.223, 17.1], [1, 0, 0], 1), sL = a.bone('stab', [-1.84, -0.223, 17.1], [1, 0, 0], -1);
      a.wing([[1.84, 16.08, 19.02, 0.1], [2.74, 17.06, 19.17, 0.08], [2.76, 16.64, 19.18, 0.08], [3.87, 17.97, 19.43, 0.06], [4.2, 18.33, 18.98, 0.05], [4.31, 18.6, 18.8, 0.04]],
        { y: -0.223, bones: [sR, sL] });
      a.fin([[0, 15.13, 18.04, 0.2], [3.15, 17.4, 18.22, 0.07]], { x: 1.86, y: 0.2, cant: -2.8, twin: true, accentFrom: 2.72 });
      a.canopy(5.7, 0.92, 0.52, 0.61, 2.1);
      a.gun(1.95, 0.4, 8.4);   // M61A1 in the right wing root
      // same launch points as the hi-detail model: AIM-7 on the conformal tanks (front, rear) and under the wing pylons,
      // AIM-9 beside the pylons' rails (outer pair first)
      a.missile(-1.5, -0.957, 7.479, 'rad'); a.missile(1.5, -0.957, 7.479, 'rad'); a.missile(-1.5, -0.984, 11.679, 'rad'); a.missile(1.5, -0.984, 11.679, 'rad');
      a.missile(-2.8, -0.531, 9.679, 'rad'); a.missile(2.8, -0.531, 9.679, 'rad');
      a.missile(-3.19, -0.12, 9.399, 'ir'); a.missile(3.19, -0.12, 9.399, 'ir'); a.missile(-2.41, -0.12, 9.399, 'ir'); a.missile(2.41, -0.12, 9.399, 'ir');
      a.tip(6.52, 0.19, 14.0); a.tip(-6.52, 0.19, 14.0);
    },
  },
  {
    id: 'f14', era: 'jet', name: 'F-14A 雄貓', en: 'F-14A TOMCAT', country: '美國', first: 1970, len: 19.1, span: 19.55,
    gun: 'M61A1 20 mm 機砲', note: '可變後掠翼艦載戰機，機翼會隨速度自動後掠。AIM-54 鳳凰飛彈極速最高、彈體最大。',
    paint: { pattern: 0, top: '#a3a7a9', bot: '#b2b6b8', c2: '#a3a7a9', c3: '#a3a7a9', scale: 0.3, rad: '#a9adaf', radZ: 1.8, glass: '#2e3944', metal: 0.05, gloss: 0.42 },
    st: { hp: 251, vab: 1240, vmax: 739, vtab: 580, vt: 431, vc: 666, vr: 180, vs: 288, vcl: 496, aab: 41, acc: 25, wb: 36, wh: 14, roll: 180, resp: 6,
      abFuel: 18.0, abRegen: 14.4, flareCd: 1.5, flareDur: 1.6, detect: 3.0, radar: 12, scan: 49, gunRate: 16, gunDmg: 10, ammo: 675 },
    loadout: [['aim54', 4], ['aim9m', 4]],
    build(a) {
      a.body([
        { z: 0, w: 0.03, h: 0.03, y: 0 }, { z: 0.8, w: 0.3, h: 0.32 }, { z: 2.2, w: 0.55, h: 0.58 },
        { z: 3.8, w: 0.68, h: 0.7, hb: 0.65, y: 0.05 }, { z: 6.0, w: 0.78, h: 0.72, hb: 0.72 }, { z: 8.0, w: 0.9, h: 0.66, hb: 0.72, n: 2.5 },
        { z: 10.0, w: 1.0, h: 0.5, hb: 0.6, n: 3 }, { z: 13.0, w: 0.95, h: 0.38, hb: 0.42, n: 3.5 }, { z: 17.0, w: 0.75, h: 0.28, hb: 0.3, n: 3.5 }, { z: 18.6, w: 0.5, h: 0.2, hb: 0.2 },
      ]);
      for (const s of [1, -1]) {
        a.loft([{ z: 7.6, w: 0.55, h: 0.62, y: -0.3, n: 4.5 }, { z: 9.0, w: 0.6, h: 0.63, y: -0.28, n: 3.5 }, { z: 13.0, w: 0.62, h: 0.6, y: -0.25, n: 2.6 },
          { z: 17.0, w: 0.58, h: 0.56, y: -0.25, n: 2.1 }, { z: 18.3, w: 0.53, h: 0.52, y: -0.25 }], { x: 1.68 * s, cap0: false, cap1: false, seg: 16 });
        a.face([1.68 * s, -0.3, 7.68], 0.5, 0.56, 4.5);
        a.nozzle(1.68 * s, -0.25, 18.25, 0.53, 0.48, 0.8);
      }
      a.wing([[0.5, 5.6, 16.5, 0.36], [1.6, 7.6, 15.6, 0.32], [2.95, 9.35, 12.7, 0.3]], { y: 0.12 });
      const wR = a.bone('swing', [2.9, 0.12, 10.7], [0, 1, 0], 1), wL = a.bone('swing', [-2.9, 0.12, 10.7], [0, 1, 0], -1);
      a.wing([[2.65, 9.55, 12.65, 0.28], [9.7, 11.45, 12.95, 0.08]], { y: 0.12, dih: 1, bones: [wR, wL] });
      const sR = a.bone('stab', [3.1, -0.05, 17.4], [1, 0, 0], 1), sL = a.bone('stab', [-3.1, -0.05, 17.4], [1, 0, 0], -1);
      a.wing([[1.9, 15.6, 18.7, 0.16], [5.1, 17.7, 18.95, 0.06]], { y: -0.05, dih: -3, bones: [sR, sL] });
      a.fin([[0, 13.6, 17.6, 0.2], [3.05, 16.25, 17.75, 0.07]], { x: 1.62, y: 0.32, cant: 5, twin: true, accentFrom: 2.7 });
      a.fin([[0, 14.4, 16.4, 0.07], [-0.62, 15.3, 16.4, 0.05]], { x: 1.75, y: -0.84, cant: -10, twin: true });
      a.canopy(5.5, 0.62, 0.5, 0.58, 2.4);
      a.gun(-0.6, -0.15, 4.2);
      a.missile(-0.55, -0.82, 9.6, 'big'); a.missile(0.55, -0.82, 9.6, 'big');
      a.missile(-0.55, -0.82, 13.8, 'big'); a.missile(0.55, -0.82, 13.8, 'big');
      a.missile(-2.25, -0.42, 8.9, 'ir', true); a.missile(2.25, -0.42, 8.9, 'ir', true);
      a.missile(-2.6, -0.3, 9.4, 'ir'); a.missile(2.6, -0.3, 9.4, 'ir');
      a.tip(9.7, 0.2, 12.9, wR); a.tip(-9.7, 0.2, 12.9, wL);
    },
  },
  {
    id: 'f4', era: 'jet', name: 'F-4E 幽靈 II', en: 'F-4E PHANTOM II', country: '美國', first: 1958, len: 19.2, span: 11.71, cg: 9.5,
    gun: 'M61A1 20 mm 機砲（加特林）', note: '越戰時期美軍的主力：雙座、雙發，機頭下方有一門每秒 100 發的加特林機砲。爬升全場最快、後燃器燒得最久、火力很重，但是轉彎吃虧，適合衝進去打了就走。',
    // the camouflage of the detailed model: dark green, medium green and tan over light grey
    paint: { pattern: 1, top: '#3a4638', bot: '#b9bab1', c2: '#596446', c3: '#8d6f55', scale: 0.4, rad: '#1c1d1f', radZ: 1.38, glass: '#3d4a4c', metal: 0.04, gloss: 0.2, vivid: 1, marks: [{ wing: [4.92, 12.3, 0.34] }, { side: [11.85, 0.1, 0.27] }] },
    // M61A1: 100 rounds/s, 372 damage/s, spins up in 0.3 s; overheats after 6.53 s of fire, cools 20 %/s, 5 s to recover
    st: { hp: 285, vab: 1500, vmax: 940, vtab: 531, vt: 382, vc: 666, vr: 216, vs: 254, vcl: 756, aab: 52, acc: 28, wb: 34, wh: 15, roll: 180, resp: 6,
      abFuel: 20, abRegen: 16, flareCd: 1.5, flareDur: 1.5, detect: 3.0, radar: 12, scan: 30,
      gunRate: 100, gunDmg: 372 / 100 / 1.35, bullet: 1550, spread: 0.46, spin: 0.3, heat: { t: 6.53, cool: 0.2, lock: 5 } },
    loadout: [['aim7', 4], ['aim9m', 4]],
    build(a) {
      // after the hi-detail model (same origin: cg): long drooped nose with the gun underneath, two canopies in one line with the spine, box intakes
      // behind splitter plates, engines that end well before the tail, a thin tail cone above them, cranked wing, drooping stabilators
      a.mat(MAT.GRAY); a.b.cyl([0, -0.45, -0.68], [0, -0.45, 0.05], 0.012, 0.026, { seg: 6 }); a.mat(MAT.PAINT);
      a.body([
        { z: 0, w: 0.03, h: 0.03, y: -0.45 }, { z: 0.3, w: 0.19, h: 0.18, hb: 0.2, y: -0.43 }, { z: 0.7, w: 0.33, h: 0.33, y: -0.4 }, { z: 1.2, w: 0.44, h: 0.44, y: -0.34 }, { z: 1.8, w: 0.49, h: 0.51, y: -0.26 }, { z: 2.4, w: 0.52, h: 0.55, y: -0.19 },
        { z: 3.0, w: 0.55, h: 0.55, y: -0.11 }, { z: 3.6, w: 0.59, h: 0.54, hb: 0.62, y: -0.04 }, { z: 4.2, w: 0.62, h: 0.58, hb: 0.68, y: 0.03 }, { z: 5.0, w: 0.68, h: 0.69, hb: 0.76, y: 0.11 }, { z: 5.9, w: 0.71, h: 0.84, hb: 0.8, y: 0.16 },
        { z: 6.7, w: 0.71, h: 0.95, hb: 0.84, y: 0.2 }, { z: 7.1, w: 0.71, h: 1.15, hb: 0.85, y: 0.21 }, { z: 8.0, w: 0.71, h: 1.07, hb: 0.89, y: 0.24, n: 2.2 }, { z: 10.5, w: 0.71, h: 1.08, hb: 0.85, y: 0.23, n: 2.2 }, { z: 13.0, w: 0.71, h: 1.12, hb: 0.88, y: 0.19, n: 2.2 }, { z: 13.95, w: 0.7, h: 1.06, hb: 0.5, y: 0.25 },
      ]);
      a.loft([{ z: 13.6, w: 0.71, h: 0.95, hb: 0.1, y: 0.36 }, { z: 14.2, w: 0.82, h: 0.94, hb: 0.08, y: 0.36 }, { z: 15.0, w: 0.62, h: 0.83, hb: 0.06, y: 0.47 }, { z: 16.0, w: 0.43, h: 0.8, hb: 0.06, y: 0.48 }, { z: 17.0, w: 0.34, h: 0.41, hb: 0.3, y: 0.82 }, { z: 18.0, w: 0.21, h: 0.25, hb: 0.22, y: 0.86 }, { z: 18.42, w: 0.08, h: 0.09, hb: 0.1, y: 0.92 }], { seg: 18 });
      a.loft([{ z: 13.7, w: 0.17, h: 0.55, hb: 0.5, y: -0.05 }, { z: 15.0, w: 0.12, h: 0.5, hb: 0.45, y: 0 }, { z: 16.2, w: 0.07, h: 0.3, hb: 0.2, y: 0.25 }], { seg: 12 });
      a.loft([{ z: 0.36, w: 0.07, h: 0.07, y: -0.88 }, { z: 0.7, w: 0.15, h: 0.18, y: -0.86 }, { z: 1.3, w: 0.18, h: 0.3, hb: 0.17, y: -0.9 }, { z: 2.2, w: 0.17, h: 0.32, hb: 0.13, y: -0.88 }, { z: 2.9, w: 0.12, h: 0.25, hb: 0.06, y: -0.8 }, { z: 3.4, w: 0.04, h: 0.15, hb: 0.02, y: -0.7 }], { seg: 12 });
      for (const s of [1, -1]) {
        a.loft([{ z: 5.78, x: 0.96 * s, w: 0.44, h: 0.62, hb: 0.62, y: 0.1, n: 4 }, { z: 7.0, x: 0.9 * s, w: 0.43, h: 0.69, hb: 0.68, y: 0.1, n: 4 }, { z: 8.0, x: 0.85 * s, w: 0.38, h: 0.72, hb: 0.7, y: 0.1, n: 4 }, { z: 10.5, x: 0.83 * s, w: 0.36, h: 0.71, hb: 0.66, y: 0.1, n: 4 },
          { z: 13.0, x: 0.82 * s, w: 0.36, h: 0.68, hb: 0.74, y: 0.1, n: 4 }, { z: 13.95, x: 0.8 * s, w: 0.36, h: 0.56, hb: 0.72, y: 0.09, n: 3 }], { cap0: false, seg: 16 });
        a.face([1.0 * s, 0.1, 5.86], 0.36, 0.56, 4); a.b.box([0.82 * s, 0.0, 5.2], 0.04, 1.04, 0.92);
        a.nozzle(0.66 * s, -0.22, 14.0, 0.465, 0.43, 0.56);
        // pylons: the inner ones carry a pair of Sidewinders each
        a.b.box([2.13 * s, -0.72, 9.3], 0.1, 0.44, 3.4); a.b.box([2.13 * s, -0.78, 8.9], 0.42, 0.06, 1.6); a.b.box([3.36 * s, -0.62, 11.1], 0.09, 0.28, 2.3);
      }
      a.wing([[1.1, 6.68, 12.79, 0.27], [4.03, 10.41, 13.51, 0.15]], { y: -0.42 });
      a.wing([[4.02, 10.07, 13.51, 0.15], [5.5, 12.13, 13.82, 0.07], [5.8, 12.85, 13.89, 0.05]], { y: -0.39, dih: 12 });
      const sR = a.bone('stab', [0.21, 0.724, 16.61], [1, 0, 0], 1), sL = a.bone('stab', [-0.21, 0.724, 16.61], [1, 0, 0], -1);
      a.wing([[0.24, 15.5, 18.08, 0.11], [2.46, 17.78, 18.34, 0.05]], { y: 0.84, dih: -23, bones: [sR, sL] });
      a.fin([[-0.32, 13.2, 18.2, 0.15], [0, 13.5, 18.28, 0.16], [1.385, 16.5, 18.35, 0.09], [1.65, 17.1, 18.4, 0.06]], { y: 1.315, accentFrom: 1.397 });
      a.canopy(5.1, 0.7, 0.41, 0.57, 2.02);
      a.gun(0, -0.91, 0.3);
      // same launch points as the hi-detail model: Sparrows half sunk into the belly, Sidewinders on the shoulders of the inner pylons
      a.missile(-0.5, -0.6, 4.105, 'rad'); a.missile(0.5, -0.6, 4.105, 'rad'); a.missile(-1.055, -0.645, 9.515, 'rad'); a.missile(1.055, -0.645, 9.515, 'rad');
      a.missile(-2.402, -0.822, 7.35, 'ir'); a.missile(2.402, -0.822, 7.35, 'ir'); a.missile(-1.858, -0.822, 7.35, 'ir'); a.missile(1.858, -0.822, 7.35, 'ir');
      a.tip(5.85, -0.09, 13.7); a.tip(-5.85, -0.09, 13.7);
    },
  },
  {
    id: 'su27', era: 'jet', name: 'Su-27 側衛', en: 'SU-27 FLANKER', country: '蘇聯／俄羅斯', first: 1977, len: 21.9, span: 14.7, cg: 10.97, flame: 'ru', tv: 1,
    gun: 'GSh-30-1 30 mm 機砲', note: '大型雙發重戰機，兩個發動機艙分開、尾部有長尾錐，向量噴口會跟著操縱桿轉動。生命值 297 和 F-22 並列最高。',
    // dark grey above, light blue-grey below, white radome, light fin caps (the look of the hi-detail model)
    paint: { pattern: 0, top: '#484d54', bot: '#9aa9b1', c2: '#484d54', c3: '#41464d', scale: 0.3, rad: '#bfc0b4', radZ: 2.7, glass: '#3a4a50', metal: 0.05, gloss: 0.3, vivid: 1, marks: [{ wing: [5.44, 14.86, 0.36] }, { side: [16.98, 2.07, 0.36] }] },
    st: { hp: 297, vab: 1496, vmax: 947, vtab: 780, vt: 506, vc: 846, vr: 180, vs: 288, vcl: 598, aab: 43, acc: 27, wb: 37, wh: 16, roll: 180, resp: 6,
      abFuel: 17.3, abRegen: 12.8, flareCd: 1.5, flareDur: 1.6, detect: 3.0, radar: 12, scan: 33, gunRate: 12, gunDmg: 15, ammo: 240 },
    loadout: [['r27r', 4], ['r73', 4]],
    build(a) {
      // after the hi-detail model (same frame): drooped nose (without its boom: the length decides how easily the aircraft is hit), hump of the spine running into the long tail boom, strakes, blended wing with
      // rails at the tips, engine bays hanging below with slanted intakes, two upright fins on shelves beside them, swivelling nozzles
      a.body([
        { z: 0, w: 0.03, h: 0.03, y: -0.3 }, { z: 0.5, w: 0.23, h: 0.23, y: -0.19 }, { z: 1, w: 0.39, h: 0.39, y: -0.11 }, { z: 2, w: 0.57, h: 0.58, y: 0.02 }, { z: 3, w: 0.65, h: 0.69, hb: 0.65, y: 0.14 },
        { z: 4, w: 0.74, h: 0.88, hb: 0.6, y: 0.17 }, { z: 5, w: 0.8, h: 1.0, hb: 0.5, y: 0.18, n: 1.9 }, { z: 6, w: 0.84, h: 1.22, hb: 0.38, y: 0.15, n: 1.8 }, { z: 7, w: 0.88, h: 1.22, hb: 0.3, y: 0.13, n: 1.7 }, { z: 8.5, w: 1.0, h: 1.15, hb: 0.28, y: 0.13, n: 1.7 },
        { z: 10, w: 1.12, h: 0.98, hb: 0.33, y: 0.2, n: 1.8 }, { z: 11, w: 1.12, h: 0.82, hb: 0.38, y: 0.25, n: 1.8 }, { z: 12.5, w: 1.0, h: 0.55, hb: 0.42, y: 0.28 }, { z: 14, w: 0.7, h: 0.32, hb: 0.4, y: 0.24, n: 2.6 }, { z: 15.7, w: 0.56, h: 0.26, hb: 0.42, y: 0.21, n: 2.8 },
        { z: 18.5, w: 0.54, h: 0.25, hb: 0.35, y: 0.1, n: 2.4 }, { z: 19.5, w: 0.53, h: 0.28, hb: 0.28, y: 0.05, n: 2.4 }, { z: 20.8, w: 0.42, h: 0.26, hb: 0.24, y: 0.04 }, { z: 21.45, w: 0.29, h: 0.2, hb: 0.17, y: 0.05 }, { z: 21.8, w: 0.13, h: 0.1, hb: 0.09, y: 0.06 }, { z: 21.94, w: 0.03, h: 0.03, y: 0.065 },
      ]);
      for (const s of [1, -1]) {
        a.loft([{ z: 9.15, w: 0.47, h: 0.42, hb: 0.44, y: -0.6, n: 5 }, { z: 10.4, w: 0.52, h: 0.52, hb: 0.46, y: -0.6, n: 5 }, { z: 12.5, w: 0.6, h: 0.75, hb: 0.46, y: -0.58, n: 3.6 }, { z: 14, w: 0.64, h: 0.86, hb: 0.46, y: -0.53, n: 2.8 },
          { z: 16, w: 0.64, h: 0.82, hb: 0.5, y: -0.42, n: 2.3 }, { z: 17.6, w: 0.61, h: 0.68, hb: 0.57, y: -0.29, n: 2.1 }, { z: 18.75, w: 0.575, h: 0.575, y: -0.235 }], { x: 1.17 * s, cap0: false, cap1: false, seg: 18 });
        a.face([1.17 * s, -0.6, 9.24], 0.43, 0.4, 5);
        a.nozzle(1.175 * s, -0.235, 18.78, 0.55, 0.44, 1.17);
        // shelf of the fin
        a.loft([{ z: 14.3, w: 0.1, h: 0.06, y: 0.3 }, { z: 15.6, w: 0.36, h: 0.2, y: 0.2, n: 3 }, { z: 18.6, w: 0.32, h: 0.22, hb: 0.24, y: 0.0, n: 3 }], { x: 1.95 * s, seg: 14 });
      }
      a.wing([[0.6, 3.3, 14.6, 0.24], [0.95, 5.7, 15.6, 0.24], [1.35, 7.95, 15.7, 0.25], [1.7, 9.15, 15.7, 0.27], [2.05, 10.05, 15.7, 0.28], [2.2, 10.54, 15.71, 0.28]], { y: 0.2, dih: 5 });
      a.wing([[2.15, 10.5, 15.7, 0.29], [7.32, 15.15, 16.99, 0.07]], { y: 0.35, dih: -1.4 });
      const sR = a.bone('stab', [3.0, -0.31, 18.2], [1, 0, 0], 1), sL = a.bone('stab', [-3.0, -0.31, 18.2], [1, 0, 0], -1);
      a.wing([[2.26, 16.53, 19.81, 0.15], [4.42, 18.58, 20.04, 0.07], [4.92, 19.05, 19.1, 0.03]], { y: -0.31, bones: [sR, sL] });
      a.fin([[0, 14.6, 18.14, 0.2], [0.35, 14.77, 18.18, 0.2], [3.28, 17.33, 18.39, 0.09], [3.64, 17.66, 18.32, 0.06]], { x: 2.2, y: 0.28, twin: true, accentFrom: 3.05 });
      a.canopy(5.0, 0.98, 0.44, 0.68, 1.62);
      a.gun(1.05, 0.42, 7.0);
      a.rail(7.395, 0.075, 13.85, 16.05); a.rail(-7.395, 0.075, 13.85, 16.05);
      // R-27R under the inner wing pylons and the engine bays, R-73 on the outer pylons and the wing tips (same stations as the hi-detail model)
      for (const [x, y, z, k, p] of [[4.64, -0.32, 12.4, 'rad', true], [1.16, -1.32, 10.5, 'rad', true], [6.21, -0.25, 13.75, 'ir', true], [7.395, -0.05, 13.1, 'ir']]) { a.missile(-x, y, z, k, p); a.missile(x, y, z, k, p); }
      a.tip(7.45, 0.08, 16.1); a.tip(-7.45, 0.08, 16.1);
    },
  },
  {
    id: 'su30', era: 'jet', name: 'Su-30 側衛-C', en: 'SU-30 FLANKER-C', country: '俄羅斯', first: 1989, len: 21.935, span: 14.7, cg: 10.97, flame: 'ru', tv: 1,
    gun: 'GSh-30-1 30 mm 機砲', note: '側衛家族的雙座多用途型，機頭加了一對鴨翼，向量噴口會跟著操縱桿轉動。生命值 296，掛 6 枚 R-77 主動雷達彈和 4 枚 R-73，加速比較慢但很耐打。',
    // very dark blue above, light blue below, white radome and fin caps (the look of the hi-detail model)
    paint: { pattern: 0, top: '#2b3242', bot: '#78a4bb', c2: '#2b3242', c3: '#293040', scale: 0.3, rad: '#cbccc6', radZ: 2.7, glass: '#3a4a50', metal: 0.05, gloss: 0.3, vivid: 1, marks: [{ wing: [5.53, 15.13, 0.36] }, { side: [17.09, 2.76, 0.36] }] },
    // GSh-30-1: 18 rounds/s, 322 damage/s; overheats after 3.45 s of fire, cools 21 %/s, 4.76 s to recover
    st: { hp: 296, vab: 1456, vmax: 927, vtab: 741, vt: 498, vc: 828, vr: 180, vs: 288, vcl: 582, aab: 36, acc: 22, wb: 36, wh: 15, roll: 180, resp: 6,
      abFuel: 18.0, abRegen: 14.4, flareCd: 1.5, flareDur: 1.6, detect: 3.0, radar: 12, scan: 33,
      gunRate: 18, gunDmg: 322 / 18 / 1.35, bullet: 1150, spread: 0.5, heat: { t: 3.45, cool: 0.21, lock: 4.76 } },
    loadout: [['r77', 6], ['r73', 4]],
    build(a) {
      // after the hi-detail model (same frame): the Su-27 with a long two-seat canopy, a higher hump behind it, canards at the ends of the strakes, taller fins, and booms that end in a point beside the swivelling nozzles
      a.body([
        { z: 0, w: 0.03, h: 0.03, y: -0.3 }, { z: 0.5, w: 0.23, h: 0.23, y: -0.19 }, { z: 1, w: 0.39, h: 0.39, y: -0.11 }, { z: 2, w: 0.57, h: 0.58, y: 0.02 }, { z: 3, w: 0.65, h: 0.69, hb: 0.65, y: 0.14 },
        { z: 4, w: 0.74, h: 0.88, hb: 0.6, y: 0.17 }, { z: 5, w: 0.8, h: 1.01, hb: 0.5, y: 0.18, n: 1.9 }, { z: 6, w: 0.86, h: 1.23, hb: 0.38, y: 0.15, n: 1.8 }, { z: 6.75, w: 0.9, h: 1.35, hb: 0.32, y: 0.13, n: 1.75 }, { z: 6.87, w: 0.92, h: 1.83, hb: 0.31, y: 0.13, n: 1.75 },
        { z: 7.5, w: 0.97, h: 1.78, hb: 0.29, y: 0.13, n: 1.7 }, { z: 8.5, w: 1.03, h: 1.57, hb: 0.28, y: 0.13, n: 1.7 }, { z: 9.3, w: 1.09, h: 1.32, hb: 0.3, y: 0.17, n: 1.75 },
        { z: 10, w: 1.12, h: 1.11, hb: 0.33, y: 0.2, n: 1.8 }, { z: 11, w: 1.12, h: 0.83, hb: 0.38, y: 0.25, n: 1.8 }, { z: 12.5, w: 1.0, h: 0.55, hb: 0.42, y: 0.28 }, { z: 14, w: 0.7, h: 0.32, hb: 0.4, y: 0.24, n: 2.6 }, { z: 15.7, w: 0.56, h: 0.26, hb: 0.42, y: 0.21, n: 2.8 },
        { z: 18.5, w: 0.54, h: 0.25, hb: 0.35, y: 0.1, n: 2.4 }, { z: 19.5, w: 0.53, h: 0.28, hb: 0.28, y: 0.05, n: 2.4 }, { z: 20.8, w: 0.42, h: 0.26, hb: 0.24, y: 0.04 }, { z: 21.45, w: 0.29, h: 0.2, hb: 0.17, y: 0.05 }, { z: 21.8, w: 0.13, h: 0.1, hb: 0.09, y: 0.06 }, { z: 21.94, w: 0.03, h: 0.03, y: 0.065 },
      ]);
      // canopy over both seats, with the frame between them
      const CAN = [[3.45, 0.24, 0.98, 0.02], [3.7, 0.38, 0.86, 0.24], [4.0, 0.44, 0.83, 0.435], [4.5, 0.455, 0.9, 0.6], [5.0, 0.457, 0.97, 0.718], [5.5, 0.465, 1.08, 0.753], [6.0, 0.464, 1.19, 0.732], [6.5, 0.451, 1.29, 0.666], [6.9, 0.42, 1.35, 0.6]];
      a.loft(CAN.map(([z, w, y, h]) => ({ z, w, h, hb: 0.12, y })), { mat: MAT.GLASS, seg: 24 });
      a.loft([5.36, 5.45].map(z => ({ z, w: 0.475, h: 0.765, hb: 0.1, y: 1.06 })), { cap0: false, cap1: false, seg: 24 });
      for (const s of [1, -1]) {
        a.loft([{ z: 9.15, w: 0.47, h: 0.42, hb: 0.44, y: -0.6, n: 5 }, { z: 10.4, w: 0.52, h: 0.52, hb: 0.46, y: -0.6, n: 5 }, { z: 12.5, w: 0.6, h: 0.75, hb: 0.46, y: -0.58, n: 3.6 }, { z: 14, w: 0.64, h: 0.86, hb: 0.46, y: -0.53, n: 2.8 },
          { z: 16, w: 0.64, h: 0.82, hb: 0.5, y: -0.42, n: 2.3 }, { z: 17.6, w: 0.61, h: 0.68, hb: 0.57, y: -0.29, n: 2.1 }, { z: 18.75, w: 0.575, h: 0.575, y: -0.235 }], { x: 1.17 * s, cap0: false, cap1: false, seg: 18 });
        a.face([1.17 * s, -0.6, 9.24], 0.43, 0.4, 5);
        a.nozzle(1.175 * s, -0.235, 18.78, 0.55, 0.44, 1.17);
        // shelf of the fin
        a.loft([{ z: 14.3, x: 1.95 * s, w: 0.1, h: 0.06, y: 0.3 }, { z: 15.6, x: 1.95 * s, w: 0.36, h: 0.2, y: 0.2, n: 3 }, { z: 18.2, x: 1.95 * s, w: 0.32, h: 0.23, hb: 0.25, y: 0.0, n: 3 }, { z: 18.75, x: 2.1 * s, w: 0.1, h: 0.06, hb: 0.08, y: -0.24, n: 2.4 }], { seg: 14 });
      }
      a.wing([[0.6, 3.3, 14.6, 0.24], [0.95, 5.55, 15.6, 0.24], [1.24, 7.0, 15.7, 0.25], [1.61, 7.6, 15.7, 0.27], [1.84, 7.9, 15.7, 0.28], [1.88, 10.05, 15.7, 0.28], [2.2, 10.54, 15.71, 0.28]], { y: 0.2, dih: 5 });
      a.wing([[2.15, 10.5, 15.7, 0.29], [7.32, 15.15, 16.99, 0.07]], { y: 0.35, dih: -1.4 });
      const cR = a.bone('canard', [1.905, 0.2, 9.15], [0.983, 0.182, 0], 1), cL = a.bone('canard', [-1.905, 0.2, 9.15], [0.983, -0.182, 0], -1);
      a.wing([[1.905, 8.45, 9.46, 0.07], [2.035, 8.09, 9.53, 0.07], [3.2, 9.65, 10.16, 0.03], [3.25, 9.77, 10.13, 0.02]], { y: 0.2, dih: 10.5, bones: [cR, cL] });
      const sR = a.bone('stab', [3.0, -0.31, 18.2], [1, 0, 0], 1), sL = a.bone('stab', [-3.0, -0.31, 18.2], [1, 0, 0], -1);
      a.wing([[2.26, 16.53, 19.81, 0.15], [4.42, 18.58, 20.04, 0.07], [4.92, 19.05, 19.1, 0.03]], { y: -0.31, bones: [sR, sL] });
      a.fin([[0, 14.32, 18.12, 0.15], [0.33, 14.6, 18.2, 0.15], [3.25, 17.0, 18.31, 0.08], [3.55, 17.24, 18.32, 0.06], [3.81, 17.45, 17.5, 0.04]], { x: 2.155, y: 0.28, twin: true, accentFrom: 3.25 });
      a.gun(0.98, 0.27, 6.9);
      a.rail(7.395, 0.075, 13.85, 16.05); a.rail(-7.395, 0.075, 13.85, 16.05);
      // R-77 on both inner pylons of each wing and under the engine bays, R-73 on the outer pylons and the wing tips (same stations and order as the hi-detail model)
      for (const [x, y, z, k, p] of [[4.64, -0.3, 12.4, 'rad', true], [3.6, -0.3, 11.46, 'rad', true], [1.16, -1.305, 10.52, 'rad', true], [6.21, -0.25, 13.75, 'ir', true], [7.395, -0.05, 13.1, 'ir']]) { a.missile(-x, y, z, k, p); a.missile(x, y, z, k, p); }
      a.tip(7.45, 0.08, 16.1); a.tip(-7.45, 0.08, 16.1);
    },
  },
  {
    id: 'typhoon', era: 'jet', name: '颱風戰鬥機', en: 'EUROFIGHTER TYPHOON', country: '英國／德國／義大利／西班牙', first: 1994, len: 15.96, span: 10.95, cg: 8.30, hitL: 16.2,
    gun: 'BK-27 27 mm 機砲', note: '鴨翼加三角翼的歐洲雙發戰機，腹下有張「笑臉」進氣口，塗裝是德國空軍的 30+69 號機。不開後燃器就有 1,240 km/h，掛流星遠程飛彈。',
    // the blue-grey of the detailed model with its faint panel lines, crosses of the German Air Force
    paint: { pattern: 0, top: '#8091a0', bot: '#8091a0', c2: '#8091a0', c3: '#8091a0', scale: 0.3, rad: '#929a98', radZ: 2.07, glass: '#3a464e', metal: 0.05, gloss: 0.3, vivid: 1, marks: [{ wing: [4.05, 11.3, 0.45] }, { side: [6.64, 0.298, 0.19] }] },
    st: { hp: 232, vab: 1510, vmax: 1240, vtab: 637, vt: 440, vc: 738, vr: 144, vs: 288, vcl: 623, aab: 47, acc: 26, wb: 40, wh: 15, roll: 190, resp: 6,
      abFuel: 16.8, abRegen: 14.4, flareCd: 1.5, flareDur: 1.6, detect: 3.0, radar: 12, scan: 39, gunRate: 14, gunDmg: 12, ammo: 210 },
    loadout: [['meteor', 4], ['irist', 4]],
    build(a) {
      // round nose, body with broad shoulders over the wide box of the intake ("smile"), spine behind the canopy, canards far in front, delta wing (52° leading edge) with pods at the tips, two nozzles side by side
      a.body([
        { z: 0, w: 0.03, h: 0.03, y: 0.05 }, { z: 0.4, w: 0.155, h: 0.14, y: 0.06 }, { z: 0.8, w: 0.27, h: 0.26, hb: 0.25, y: 0.1 }, { z: 1.4, w: 0.41, h: 0.39, hb: 0.37, y: 0.16 }, { z: 2.1, w: 0.51, h: 0.52, hb: 0.44, y: 0.21 },
        { z: 3.0, w: 0.62, h: 0.58, hb: 0.48, y: 0.25 }, { z: 4.0, w: 0.72, h: 0.62, hb: 0.5, y: 0.28 }, { z: 5.0, w: 0.79, h: 0.68, hb: 0.72, y: 0.26 }, { z: 6.2, w: 0.87, h: 0.68, hb: 0.72, y: 0.2, n: 2.1 },
        { z: 7.2, w: 0.93, h: 0.68, hb: 0.7, y: 0.12, n: 2.3 }, { z: 9.0, w: 1.02, h: 0.68, hb: 0.7, y: 0.05, n: 2.4 }, { z: 11.5, w: 1.09, h: 0.68, hb: 0.64, y: 0.02, n: 2.5 }, { z: 12.8, w: 1.1, h: 0.66, hb: 0.62, y: -0.01, n: 2.6 }, { z: 13.7, w: 1.04, h: 0.52, hb: 0.48, y: -0.06, n: 2.8 },
      ]);
      a.loft([{ z: 4.6, w: 0.5, h: 0.5, hb: 0.2, y: 0.78 }, { z: 6.2, w: 0.42, h: 0.43, hb: 0.3, y: 0.74 }, { z: 7.5, w: 0.3, h: 0.35, hb: 0.3, y: 0.7 }, { z: 9.0, w: 0.22, h: 0.27, hb: 0.3, y: 0.65 }, { z: 11.0, w: 0.19, h: 0.2, hb: 0.3, y: 0.59 }, { z: 13.6, w: 0.16, h: 0.16, hb: 0.2, y: 0.54 },
        { z: 14.75, w: 0.13, h: 0.1, hb: 0.1, y: 0.5, n: 4 }, { z: 15.02, w: 0.1, h: 0.08, hb: 0.08, y: 0.5, n: 3 }], { seg: 16 });
      a.loft([{ z: 4.95, w: 0.87, h: 0.3, hb: 0.3, y: -0.67, n: 4 }, { z: 6.2, w: 0.95, h: 0.36, hb: 0.31, y: -0.6, n: 4 }, { z: 7.5, w: 1.16, h: 0.4, hb: 0.32, y: -0.55, n: 3.4 }, { z: 10.0, w: 1.24, h: 0.36, hb: 0.3, y: -0.48, n: 3.2 }, { z: 12.0, w: 1.2, h: 0.3, hb: 0.25, y: -0.38, n: 3 }, { z: 13.66, w: 1.02, h: 0.22, hb: 0.18, y: -0.36, n: 3 }], { cap0: false, seg: 20 });
      a.face([0, -0.67, 5.0], 0.82, 0.26, 4);
      a.loft([{ z: 8.98, w: 0.02, h: 0.02, y: 0.97 }, { z: 9.3, w: 0.13, h: 0.11, y: 0.98 }, { z: 10.4, w: 0.13, h: 0.12, hb: 0.2, y: 0.96 }, { z: 11.9, w: 0.08, h: 0.1, hb: 0.3, y: 0.9 }], { seg: 12 });
      a.wing([[0.95, 5.95, 13.35, 0.3], [1.3, 6.4, 13.12, 0.27], [3.0, 8.58, 13.03, 0.2], [5.38, 11.63, 12.91, 0.09]], { y: -0.305, dih: -0.4 });
      const cR = a.bone('canard', [0.67, 0.172, 3.05], [0.9632, -0.2689, 0], 1), cL = a.bone('canard', [-0.67, 0.172, 3.05], [0.9632, 0.2689, 0], -1);
      a.wing([[0.6, 2.5, 3.96, 0.1], [1.9, 3.84, 4.37, 0.035], [1.96, 4.0, 4.33, 0.02]], { y: 0.359, dih: -15.6, bones: [cR, cL] });
      a.fin([[0, 10.1, 14.55, 0.24], [0.5, 11.45, 14.75, 0.17], [2.4, 14.15, 15.24, 0.1], [2.8, 14.72, 15.86, 0.07], [2.97, 15.02, 15.7, 0.04]], { y: 0.6, accentFrom: 2.63 });
      for (const s of [1, -1]) {
        a.nozzle(0.4875 * s, -0.108, 13.66, 0.5, 0.395, 1.2);
        a.loft([{ z: 10.88, x: 5.472 * s, w: 0.02, h: 0.02, y: -0.37 }, { z: 11.25, x: 5.472 * s, w: 0.1, h: 0.1, y: -0.35 }, { z: 11.9, x: 5.472 * s, w: 0.13, h: 0.13, y: -0.33 }, { z: 12.8, x: 5.472 * s, w: 0.125, h: 0.125, y: -0.3 }, { z: 13.25, x: 5.472 * s, w: 0.09, h: 0.09, y: -0.285 }, { z: 13.37, x: 5.472 * s, w: 0.02, h: 0.02, y: -0.285 }], { seg: 12 });
      }
      a.canopy(4.25, 0.79, 0.5, 0.75, 1.92);
      a.gun(0.998, -0.352, 5.72);
      // Meteor at the lower edges of the body, IRIS-T on the outer launchers and the middle pylons (same stations and order as the hi-detail model)
      for (const [x, y, z, k, p] of [[0.926, -0.86, 5.08, 'rad'], [1.046, -0.76, 9.78, 'rad'], [4.62, -0.77, 9.25, 'ir', true], [2.79, -0.822, 8.2, 'ir', true]]) { a.missile(-x, y, z, k, p); a.missile(x, y, z, k, p); }
      a.tip(5.58, -0.3, 12.9); a.tip(-5.58, -0.3, 12.9);
    },
  },
  {
    id: 'rafale', era: 'jet', name: '陣風 F3-R', en: 'RAFALE F3-R', country: '法國', first: 1986, len: 15.27, span: 10.9,
    gun: 'GIAT 30M791 30 mm 機砲', note: '法國的鴨翼三角翼雙發戰機。全掛 8 枚 MICA IR 紅外線飛彈：中程也能鎖定（11.5 公里），轉向靈活，也不容易被熱焰彈騙走。',
    // the grey of the detailed model with its faint panel lines, French roundels
    paint: { pattern: 0, top: '#80858a', bot: '#7c8083', c2: '#80858a', c3: '#80858a', scale: 0.3, rad: '#87857f', radZ: 1.45, glass: '#3f4a4e', metal: 0.05, gloss: 0.3, vivid: 1, marks: [{ wing: [4.5, 11.05, 0.285] }, { side: [6.98, -0.02, 0.2] }] },
    // GIAT 30: 24 rounds/s, 365 damage/s; overheats after 2.55 s of fire, cools 21 %/s, 4.76 s to recover
    st: { hp: 204, vab: 1389, vmax: 1230, vtab: 680, vt: 422, vc: 792, vr: 144, vs: 198, vcl: 486, aab: 46, acc: 29, wb: 40, wh: 15, roll: 230, resp: 7,
      abFuel: 15.6, abRegen: 14.4, flareCd: 1.5, flareDur: 1.6, detect: 3.0, radar: 12, scan: 33,
      gunRate: 24, gunDmg: 365 / 24 / 1.35, bullet: 1400, spread: 0.5, heat: { t: 2.55, cool: 0.21, lock: 4.76 } },
    loadout: [['micair', 8]],
    build(a) {
      // after the hi-detail model (same origin): drooped nose with the fixed refuelling probe, bubble canopy running into the spine, intakes under the
      // sharp shoulders, close-coupled canards, strakes, cropped delta wing (45° leading edge) that droops, fin with a pod on top, two nozzles side by side
      a.body([
        { z: 0, w: 0.03, h: 0.03, y: -0.445 }, { z: 0.3, w: 0.1, h: 0.09, y: -0.412 }, { z: 0.7, w: 0.2, h: 0.18, y: -0.36 }, { z: 1.5, w: 0.375, h: 0.36, y: -0.27 },
        { z: 2.4, w: 0.52, h: 0.5, hb: 0.53, y: -0.165 }, { z: 3.3, w: 0.71, h: 0.49, hb: 0.72, y: -0.03 }, { z: 4.4, w: 1.0, h: 0.41, hb: 0.87, y: 0.09 },
        { z: 5.2, w: 1.16, h: 0.38, hb: 0.94, y: 0.13, n: 2.1 }, { z: 6.2, w: 1.28, h: 0.35, hb: 0.96, y: 0.11, n: 2.3 }, { z: 7.0, w: 1.32, h: 0.37, hb: 1.03, y: 0.08, n: 2.5 },
        { z: 8.0, w: 1.3, h: 0.42, hb: 1.0, y: 0.04, n: 2.6 }, { z: 10.5, w: 1.2, h: 0.45, hb: 0.91, y: 0.01, n: 2.6 }, { z: 12.4, w: 1.09, h: 0.42, hb: 0.76, y: -0.01, n: 2.6 }, { z: 13.62, w: 0.95, h: 0.28, hb: 0.6, y: -0.02, n: 2.4 },
      ]);
      a.loft([{ z: 5.2, w: 0.46, h: 0.52, hb: 0.2, y: 0.5 }, { z: 6.2, w: 0.42, h: 0.42, hb: 0.2, y: 0.43 }, { z: 7.0, w: 0.35, h: 0.3, hb: 0.2, y: 0.43 }, { z: 8.0, w: 0.26, h: 0.19, hb: 0.2, y: 0.42 },
        { z: 10.5, w: 0.23, h: 0.14, hb: 0.2, y: 0.415, n: 2.6 }, { z: 13.5, w: 0.22, h: 0.15, hb: 0.17, y: 0.405, n: 3 }, { z: 14.4, w: 0.21, h: 0.14, hb: 0.14, y: 0.405, n: 4 }, { z: 14.48, w: 0.17, h: 0.11, hb: 0.11, y: 0.405, n: 4 }], { seg: 16 });
      a.loft([{ z: 1.63, w: 0.03, h: 0.03, x: 1.147, y: 0.812 }, { z: 1.98, w: 0.042, h: 0.042, x: 1.125, y: 0.815 }, { z: 2.2, w: 0.046, h: 0.046, x: 1.03, y: 0.755 }, { z: 2.72, w: 0.066, h: 0.066, x: 0.4, y: 0.165 }], { seg: 8 });
      for (const s of [1, -1]) {
        a.loft([{ z: 5.08, x: 0.85 * s, w: 0.45, h: 0.42, hb: 0.42, y: -0.52, n: 3 }, { z: 6.2, x: 0.86 * s, w: 0.47, h: 0.42, hb: 0.43, y: -0.52, n: 3 }, { z: 7.8, x: 0.86 * s, w: 0.45, h: 0.4, hb: 0.42, y: -0.53, n: 2.6 }], { cap0: false, seg: 16 });
        a.face([0.85 * s, -0.52, 5.12], 0.41, 0.38, 3);
        a.nozzle(0.505 * s, -0.17, 13.7, 0.43, 0.39, 0.5);
      }
      a.wing([[1.15, 5.45, 12.97, 0.1], [1.36, 5.62, 12.96, 0.13], [1.88, 7.75, 12.91, 0.19], [5.2, 11.11, 12.63, 0.07]], { y: -0.225, dih: -4.1 });
      const cR = a.bone('canard', [1.36, 0.2248, 5.95], [1, 0, 0], 1), cL = a.bone('canard', [-1.36, 0.2248, 5.95], [1, 0, 0], -1);
      a.wing([[1.35, 5.23, 6.47, 0.08], [2.48, 6.22, 6.92, 0.035], [2.68, 6.56, 6.95, 0.02]], { y: 0.217, dih: 6, bones: [cR, cL] });
      a.fin([[0, 10.0, 14.07, 0.24], [0.2, 10.77, 14.16, 0.2], [0.5, 11.36, 14.29, 0.17], [2.05, 13.58, 14.99, 0.07]], { y: 0.55 });
      a.loft([{ z: 13.28, w: 0.03, h: 0.03, y: 2.69 }, { z: 13.6, w: 0.09, h: 0.1, y: 2.69 }, { z: 14.2, w: 0.11, h: 0.12, y: 2.69 }, { z: 14.95, w: 0.1, h: 0.11, y: 2.69 }, { z: 15.27, w: 0.06, h: 0.07, y: 2.69 }], { seg: 12 });
      a.mat(MAT.ACCENT); a.b.fin([[0, 13.7, 15.12, 0.03], [0.2, 13.92, 14.96, 0.03], [0.36, 14.25, 14.6, 0.02]], { y: 2.8 }); a.mat(MAT.PAINT);
      a.canopy(4.26, 0.46, 0.46, 0.66, 1.86);
      a.gun(1.36, -0.46, 6.85);
      a.rail(5.335, -0.545, 10.44, 12.94); a.rail(-5.335, -0.545, 10.44, 12.94);
      // MICA IR, fired from the fuselage outward (same stations as the hi-detail model)
      for (const [x, y, z, p] of [[1.25, -0.7, 9.45], [2.95, -0.88, 8.5, true], [4.27, -0.913, 9.4, true], [5.548, -0.55, 9.6]]) { a.missile(-x, y, z, 'ir', p); a.missile(x, y, z, 'ir', p); }
      a.tip(5.42, -0.53, 12.9); a.tip(-5.42, -0.53, 12.9);
    },
  },
  {
    id: 'm2000', era: 'jet', name: '幻象 2000-5', en: 'MIRAGE 2000-5', country: '法國', first: 1978, len: 14.36, span: 9.13, cg: 7.11, hitL: 14.4,
    gun: 'DEFA 554 30 mm 機砲 ×2', note: '沒有水平尾翼的純三角翼，塗裝是台灣空軍的 2040 號機。加速和爬升最快，但急轉彎掉速很兇。',
    // the two light greys of the detailed model (its camouflage is drawn in 23_skins.js) and the national emblem in full colour
    paint: { pattern: 0, top: '#bdbfc3', bot: '#b6b7b8', c2: '#bdbfc3', c3: '#b9bbbf', scale: 0.3, rad: '#7a7f87', radZ: 1.89, glass: '#3a444a', metal: 0.05, gloss: 0.3, vivid: 1, marks: [{ wing: [2.87, 10.02, 0.36] }, { side: [12.36, 0.14, 0.28] }], markStyle: 'roc', markCol: '#123fb0', markCol2: '#ffffff' },
    st: { hp: 223, vab: 1509, vmax: 907, vtab: 558, vt: 362, vc: 810, vr: 144, vs: 216, vcl: 653, aab: 57, acc: 34, wb: 40, wh: 15, roll: 175, resp: 6,
      abFuel: 14.4, abRegen: 14.4, flareCd: 1.5, flareDur: 1.6, detect: 3.0, radar: 12, scan: 33, gunRate: 18, gunDmg: 12, ammo: 270 },
    loadout: [['s530d', 4], ['magic', 4]],
    build(a) {
      // after the hi-detail model (same origin): slim fuselage with the spine behind the canopy, half-round intakes with their cones beside it, further aft one body with the engine;
      // delta wing with rounded tips, fin with the housing of the brake parachute at its foot
      a.body([
        { z: 0, w: 0.02, h: 0.02, y: -0.6 }, { z: 0.3, w: 0.094, h: 0.1, hb: 0.09, y: -0.582 }, { z: 0.6, w: 0.156, h: 0.173, hb: 0.16, y: -0.556 }, { z: 1, w: 0.246, h: 0.256, hb: 0.254, y: -0.524 }, { z: 1.5, w: 0.331, h: 0.349, y: -0.492 },
        { z: 2.1, w: 0.404, h: 0.423, y: -0.443 }, { z: 2.6, w: 0.437, h: 0.49, hb: 0.46, y: -0.4, n: 2.2 }, { z: 3.2, w: 0.444, h: 0.485, hb: 0.475, y: -0.387, n: 2.5 }, { z: 3.8, w: 0.444, h: 0.49, hb: 0.46, y: -0.385, n: 2.5 }, { z: 4.15, w: 0.436, h: 0.7, hb: 0.457, y: -0.383, n: 2.4 }, { z: 4.6, w: 0.424, h: 1.02, hb: 0.456, y: -0.381, n: 2.3 },
        { z: 5.2, w: 0.42, h: 0.95, hb: 0.456, y: -0.31, n: 2.3 }, { z: 5.8, w: 0.42, h: 0.862, hb: 0.456, y: -0.24, n: 2.3 }, { z: 7, w: 0.43, h: 0.788, hb: 0.4, y: -0.22, n: 2.3 }, { z: 8.6, w: 0.42, h: 0.66, hb: 0.4, y: -0.145, n: 2.2 },
      ]);
      a.body([
        { z: 6.5, w: 0.86, h: 0.61, hb: 0.5, y: -0.235 }, { z: 7.04, w: 0.892, h: 0.726, hb: 0.561, y: -0.22 }, { z: 7.7, w: 0.784, h: 0.691, hb: 0.623, y: -0.18 }, { z: 8.41, w: 0.69, h: 0.659, hb: 0.672, y: -0.145, n: 1.9 }, { z: 9.3, w: 0.666, h: 0.667, hb: 0.694, y: -0.135, n: 2.1 },
        { z: 10.25, w: 0.65, h: 0.671, hb: 0.7, y: -0.125, n: 2.2 }, { z: 11.04, w: 0.694, h: 0.66, hb: 0.685, y: -0.1, n: 2.3 }, { z: 11.8, w: 0.71, h: 0.661, hb: 0.653, y: -0.075, n: 2.3 }, { z: 12.4, w: 0.698, h: 0.642, hb: 0.625, y: -0.045, n: 2.3 }, { z: 12.97, w: 0.652, h: 0.617, hb: 0.605, y: -0.015, n: 2.1 }, { z: 13.38, w: 0.596, h: 0.59, y: 0.002 },
      ], { cap1: false });
      for (const s of [1, -1]) {
        a.loft([{ z: 4.66, w: 0.425, h: 0.412, hb: 0.42, x: 0.52 * s, y: -0.255 }, { z: 5.1, w: 0.503, h: 0.48, hb: 0.453, x: 0.48 * s, y: -0.245, n: 2.1 }, { z: 5.6, w: 0.53, h: 0.559, hb: 0.478, x: 0.445 * s, y: -0.242, n: 2.2 }, { z: 6.2, w: 0.654, h: 0.635, hb: 0.512, x: 0.29 * s, y: -0.238, n: 2.2 }, { z: 7.04, w: 0.89, h: 0.724, hb: 0.559, y: -0.22 }], { cap0: false, cap1: false, seg: 20 });
        a.face([0.52 * s, -0.255, 4.76], 0.405, 0.39); a.mat(MAT.GRAY); a.b.cyl([0.47 * s, -0.255, 4.26], [0.47 * s, -0.255, 4.8], 0.008, 0.27, { seg: 14 }); a.mat(MAT.PAINT);
        a.b.box([2.33 * s, -0.75, 8.42], 0.09, 0.36, 1.9); a.b.box([3.32 * s, -0.75, 9.5], 0.08, 0.36, 1.6); a.b.box([0.74 * s, -0.83, 5.79], 0.09, 0.32, 1.9); a.b.box([0.95 * s, -0.8, 9.95], 0.09, 0.32, 1.9);
        for (const [x, r] of [[1.09, 0.046], [2.24, 0.04], [2.53, 0.04], [3.72, 0.034]]) a.b.box([x * s, -0.62, 11.0], r * 1.8, r * 2.2, 0.9);
      }
      a.wing([[0.6, 4.73, 11.887, 0.29], [1.18, 5.664, 11.854, 0.288], [2, 6.981, 11.807, 0.221], [3, 8.587, 11.75, 0.142], [4.2, 10.514, 11.681, 0.053], [4.4, 10.792, 11.669, 0.037], [4.5, 10.985, 11.664, 0.026], [4.565, 11.37, 11.66, 0.012]], { y: -0.485, dih: -2 });
      a.wing([[0.8, 4.93, 5.785, 0.02], [1.0, 5, 5.76, 0.02], [1.065, 5.34, 5.7, 0.012]], { y: -0.04 });
      a.fin([[0, 9.35, 13.13, 0.17], [0.33, 9.866, 13.2, 0.165], [0.64, 10.41, 13.27, 0.15], [1, 10.94, 13.35, 0.125], [1.94, 12.18, 13.55, 0.066], [2.34, 12.708, 13.64, 0.044], [2.5, 12.95, 13.55, 0.02]], { y: 0.46, accentFrom: 2.147 });
      a.loft([{ z: 10.1, w: 0.03, h: 0.06, hb: 0.2, y: 0.65 }, { z: 10.8, w: 0.114, h: 0.114, hb: 0.3, y: 0.655 }, { z: 13.62, w: 0.114, h: 0.114, y: 0.72 }, { z: 13.785, w: 0.065, h: 0.065, y: 0.72 }], { seg: 14 });
      a.nozzle(0, 0.002, 13.35, 0.585, 0.475, 0.64);
      a.canopy(3.61, 0.13, 0.385, 0.575, 1.065);
      a.gun(0.3, -0.79, 4.49); a.gun(-0.3, -0.79, 4.49);
      // Super 530D at the corners of the fuselage, Magic II under the wings, the outer ones first (same stations and order as the hi-detail model)
      for (const [x, y, z, k] of [[0.74, -1.075, 3.925, 'rad'], [0.95, -1.04, 8.085, 'rad'], [3.32, -1.014, 7.93, 'ir'], [2.33, -1.01, 6.93, 'ir']]) { a.missile(-x, y, z, k); a.missile(x, y, z, k); }
      a.tip(4.55, -0.635, 11.47); a.tip(-4.55, -0.635, 11.47);
    },
  },
  {
    id: 'idf', era: 'jet', name: 'F-CK-1 經國號', en: 'F-CK-1 CHING-KUO', country: '中華民國', first: 1989, len: 14.21, span: 9.46,
    gun: 'M61A1 20 mm 機砲', note: '臺灣自製的雙發防禦戰機，兩側進氣口加翼端飛彈。轉向和 F-16 一樣利落，機體更耐打、加速更快。',
    // ROC Air Force air-superiority grey as on the AIDC three-view: darker grey on top, light grey sides and belly
    paint: { pattern: 0, top: '#9ba1a6', bot: '#d3d6d7', c2: '#9ba1a6', c3: '#9ba1a6', scale: 0.25, rad: '#575c60', radZ: 1.3, glass: '#3b5566', metal: 0.06, gloss: 0.36,
      marks: [{ wing: [3.2, 8.78, 0.32] }], markStyle: 'roc', markCol: '#22388c', markCol2: '#f2f2ee' },
    st: { hp: 200, vab: 1400, vmax: 826, vtab: 679, vt: 528, vc: 738, vr: 144, vs: 234, vcl: 416, aab: 57, acc: 38, wb: 41, wh: 15, roll: 240, resp: 8,
      abFuel: 14.4, abRegen: 12.0, flareCd: 1.5, flareDur: 1.6, detect: 3.0, radar: 12, scan: 33, gunRate: 16, gunDmg: 10, ammo: 500 },
    loadout: [['aim120', 4], ['aim9m', 2]],
    build(a) {
      // after the AIDC three-view: drooped radome with a long pitot, bubble canopy, kidney intakes under long LERX,
      // wide twin-engine rear fuselage, slightly forward-swept wing trailing edge, swept fin and all-moving tail
      a.mat(MAT.GRAY); a.b.cyl([0, -0.6, -0.92], [0, -0.6, 0.06], 0.014, 0.03, { seg: 6 }); a.mat(MAT.PAINT);
      a.body([
        { z: 0, w: 0.03, h: 0.03, y: -0.6 }, { z: 0.6, w: 0.2, h: 0.17, y: -0.52 }, { z: 1.25, w: 0.37, h: 0.26, y: -0.42 },
        { z: 2.0, w: 0.45, h: 0.36, y: -0.33 }, { z: 2.8, w: 0.47, h: 0.42, hb: 0.44, y: -0.22 }, { z: 4.0, w: 0.5, h: 0.46, hb: 0.46, y: -0.18, n: 2.2 },
        { z: 5.5, w: 0.58, h: 0.64, hb: 0.62, y: -0.1, n: 2.4 }, { z: 7.0, w: 0.68, h: 0.56, hb: 0.6, y: -0.16, n: 2.6 },
        { z: 9.0, w: 0.9, h: 0.58, hb: 0.6, y: -0.16, n: 2.8 }, { z: 10.6, w: 1.0, h: 0.6, hb: 0.6, y: -0.12, n: 3 },
        { z: 11.8, w: 0.98, h: 0.52, hb: 0.52, y: -0.06, n: 3 }, { z: 12.7, w: 0.84, h: 0.42, hb: 0.42, y: -0.04, n: 3 },
        { z: 13.35, w: 0.66, h: 0.33, hb: 0.33, y: -0.03, n: 3 },
      ]);
      for (const s of [1, -1]) {
        a.loft([{ z: 4.9, w: 0.36, h: 0.27, hb: 0.27, y: -0.18, n: 2.4 }, { z: 5.9, w: 0.37, h: 0.3, y: -0.2, n: 2.4 }, { z: 8.6, w: 0.3, h: 0.3, y: -0.2 }], { x: 0.8 * s, cap0: false, seg: 14 });
        a.face([0.8 * s, -0.18, 4.98], 0.31, 0.24);
      }
      a.wing([[0.45, 3.9, 10.25, 0.2], [1.13, 5.8, 10.17, 0.2], [1.6, 6.85, 10.06, 0.19], [4.03, 8.36, 9.42, 0.07]], { y: 0.02, dih: -2 });
      const sR = a.bone('stab', [1.55, -0.12, 12.25], [1, 0, 0], 1), sL = a.bone('stab', [-1.55, -0.12, 12.25], [1, 0, 0], -1);
      a.wing([[0.95, 11.05, 13.2, 0.12], [2.9, 12.57, 13.12, 0.04]], { y: -0.12, bones: [sR, sL] });
      a.fin([[0, 9.6, 13.3, 0.24], [0.4, 10.3, 13.3, 0.2], [1.96, 12.2, 13.3, 0.07]], { y: 0.56, accentFrom: 1.45 });
      a.nozzle(0.31, -0.04, 12.5, 0.33, 0.3, 0.88); a.nozzle(-0.31, -0.04, 12.5, 0.33, 0.3, 0.88);
      a.canopy(4.05, 0.32, 0.47, 0.44, 1.7);
      { const t = (3.15 - 4.05) / 1.7, k = Math.sqrt(1 - t * t);   // windscreen frame
        a.mat(MAT.DARK); a.b.loft([{ z: 3.15, w: 0.47 * k + 0.012, h: 0.44 * k + 0.012, hb: 0.05, y: 0.32 }, { z: 3.2, w: 0.47 * k + 0.012, h: 0.44 * k + 0.012, hb: 0.05, y: 0.32 }], { cap0: false, cap1: false, seg: 16 }); a.mat(MAT.PAINT); }
      a.gun(-0.62, 0.18, 4.3);
      a.rail(4.1, -0.11, 8.0, 9.55); a.rail(-4.1, -0.11, 8.0, 9.55);
      a.missile(-2.1, -0.5, 6.6, 'rad', true); a.missile(2.1, -0.5, 6.6, 'rad', true);
      a.missile(0, -0.86, 4.25, 'rad'); a.missile(0, -0.88, 7.95, 'rad');      // two in line under the belly, the front one goes first
      a.missile(-4.18, -0.12, 7.9, 'ir'); a.missile(4.18, -0.12, 7.9, 'ir');
      a.tip(4.1, -0.11, 9.3); a.tip(-4.1, -0.11, 9.3);
    },
  },
  {
    id: 'mig21', era: 'jet', name: 'MiG-21bis 魚床', en: 'MIG-21BIS FISHBED', country: '蘇聯', first: 1955, len: 14.5, span: 7.15, flame: 'ru',
    gun: 'GSh-23L 23 mm 機砲', est: true, note: '機頭進氣、中央有震波錐的經典三角翼，產量最多的超音速戰機。（這架的數值是估計值）',
    paint: { pattern: 3, top: '#b9bec2', bot: '#c5c9cc', c2: '#b9bec2', c3: '#b9bec2', scale: 0.3, glass: '#2f3b45', metal: 0.72, gloss: 0.6 },
    st: { hp: 165, vab: 1420, vmax: 790, vtab: 600, vt: 450, vc: 760, vr: 144, vs: 270, vcl: 580, aab: 52, acc: 28, wb: 34, wh: 14, roll: 200, resp: 6,
      abFuel: 12.0, abRegen: 14.4, flareCd: 1.5, flareDur: 1.6, detect: 3.0, radar: 12, scan: 30, gunRate: 16, gunDmg: 11, ammo: 260 },
    loadout: [['r3r', 2], ['r60', 2]],
    build(a) {
      a.body([
        { z: 0.0, w: 0.4, h: 0.4 }, { z: 0.5, w: 0.46, h: 0.46 }, { z: 2.0, w: 0.56, h: 0.58 }, { z: 4.0, w: 0.62, h: 0.64 },
        { z: 7.0, w: 0.64, h: 0.64 }, { z: 10.0, w: 0.6, h: 0.6 }, { z: 12.5, w: 0.52, h: 0.52 }, { z: 13.7, w: 0.47, h: 0.47 },
      ], { cap0: false, cap1: false });
      a.face([0, 0, 0.6], 0.42, 0.42);
      a.mat(MAT.GRAY); a.b.cyl([0, 0, -0.75], [0, 0, 0.25], 0.004, 0.27, { seg: 14 }); a.b.cyl([0, 0, 0.25], [0, 0, 0.7], 0.27, 0.3, { seg: 14 }); a.mat(MAT.PAINT);
      a.loft([{ z: 4.4, w: 0.16, h: 0.02, y: 0.58 }, { z: 5.4, w: 0.26, h: 0.28, hb: 0.05, y: 0.58 }, { z: 9.5, w: 0.24, h: 0.22, hb: 0.05, y: 0.58 }, { z: 12.4, w: 0.16, h: 0.02, y: 0.55 }], { seg: 12 });
      a.canopy(3.7, 0.5, 0.36, 0.44, 1.15);
      a.wing([[0.55, 6.0, 10.8, 0.28], [3.58, 10.45, 11.0, 0.05]], { y: -0.12 });
      const sR = a.bone('stab', [1.0, -0.2, 12.8], [1, 0, 0], 1), sL = a.bone('stab', [-1.0, -0.2, 12.8], [1, 0, 0], -1);
      a.wing([[0.45, 11.7, 13.5, 0.12], [1.95, 13.1, 13.9, 0.05]], { y: -0.2, bones: [sR, sL] });
      a.fin([[0, 9.0, 13.2, 0.22], [2.4, 12.3, 13.6, 0.07]], { y: 0.5, accentFrom: 1.6 });
      a.fin([[0, 11.4, 13.0, 0.08], [-0.55, 12.2, 13.0, 0.05]], { y: -0.5 });
      a.nozzle(0, 0, 13.6, 0.46, 0.43, 0.9);
      a.mat(MAT.DARK); a.b.cyl([0.1, 0.4, -1.2], [0.1, 0.4, 0.6], 0.03, 0.035, { seg: 6 }); a.mat(MAT.PAINT);
      a.gun(0, -0.62, 5.0);
      a.missile(-2.35, -0.46, 8.2, 'rad', true); a.missile(2.35, -0.46, 8.2, 'rad', true);
      a.missile(-1.55, -0.5, 7.4, 'ir', true); a.missile(1.55, -0.5, 7.4, 'ir', true);
      a.tip(3.6, -0.12, 10.9); a.tip(-3.6, -0.12, 10.9);
    },
  },
  {
    id: 'p51', era: 'prop', name: 'P-51D 野馬', en: 'P-51D MUSTANG', country: '美國', first: 1940, len: 9.83, span: 11.28,
    gun: 'M2 12.7 mm 機槍 ×6', est: true, note: '二戰長程護航戰鬥機，腹部散熱器進氣口與水滴座艙罩是招牌，塗著諾曼第登陸條紋。高速性能最好。',
    paint: { pattern: 3, top: '#b8bdc1', bot: '#c2c6c9', c2: '#b8bdc1', c3: '#b8bdc1', scale: 0.3, glass: '#34404a', metal: 0.7, gloss: 0.58, stripes: true, band: [7.0, 8.0] },
    st: { hp: 100, vab: 703, vmax: 655, vtab: 470, vt: 440, vc: 420, vr: 110, vs: 160, vcl: 330, aab: 11, acc: 8.5, wb: 30, wh: 15, roll: 150, resp: 6,
      abFuel: 20, abRegen: 15, flareCd: 0, flareDur: 0, detect: 4.0, radar: 0, scan: 0, gunRate: 22, gunDmg: 3.2, ammo: 1600, prop: true, bullet: 870 },
    loadout: [],
    build(a) {
      a.prop(-0.05, 0.05, 1.7, 4, 0.32, 0.55);
      a.body([
        { z: 0.3, w: 0.33, h: 0.37, y: 0.05 }, { z: 1.0, w: 0.42, h: 0.5, hb: 0.48, y: 0.05, n: 2.4 }, { z: 2.6, w: 0.44, h: 0.52, hb: 0.5, y: 0.05, n: 2.5 },
        { z: 3.8, w: 0.45, h: 0.6, hb: 0.55, y: 0.05, n: 2.3 }, { z: 5.2, w: 0.42, h: 0.6, hb: 0.55, y: 0.05 }, { z: 7.0, w: 0.3, h: 0.5, hb: 0.45, y: 0.1 },
        { z: 8.6, w: 0.18, h: 0.4, hb: 0.32, y: 0.18 }, { z: 9.8, w: 0.05, h: 0.25, hb: 0.14, y: 0.25 },
      ]);
      a.loft([{ z: 4.3, w: 0.26, h: 0.22, y: -0.64, n: 3 }, { z: 5.2, w: 0.3, h: 0.25, y: -0.64, n: 3 }, { z: 6.8, w: 0.24, h: 0.2, y: -0.6 }, { z: 7.7, w: 0.1, h: 0.06, y: -0.52 }], { cap0: false, seg: 12 });
      a.face([0, -0.64, 4.34], 0.23, 0.19);
      a.wing([[0.4, 2.8, 5.3, 0.36], [5.5, 3.72, 4.88, 0.1], [5.66, 3.95, 4.75, 0.06]], { y: -0.42, dih: 5 });
      a.wing([[0.15, 8.4, 9.75, 0.12], [2.05, 8.95, 9.6, 0.05]], { y: 0.22 });
      a.fin([[0, 7.5, 9.9, 0.16], [0.6, 8.55, 9.95, 0.13], [1.5, 9.12, 9.85, 0.08], [1.72, 9.35, 9.72, 0.04]], { y: 0.35, accentFrom: 1.15 });
      a.canopy(4.3, 0.55, 0.32, 0.44, 0.95);
      a.mat(MAT.DARK); for (const s of [1, -1]) for (let i = 0; i < 6; i++) a.b.box([0.43 * s, 0.24, 1.0 + i * 0.25], 0.08, 0.06, 0.14); a.mat(MAT.PAINT);
      for (const s of [1, -1]) for (const x of [2.0, 2.3, 2.6]) a.gun(x * s, -0.36, 3.1);
      a.tip(5.65, -0.0, 4.4); a.tip(-5.65, 0.0, 4.4);
    },
  },
  {
    id: 'spit', era: 'prop', name: '噴火 Mk IX', en: 'SPITFIRE MK IX', country: '英國', first: 1936, len: 9.47, span: 11.23,
    gun: '西斯帕諾 20 mm ×2 + 白朗寧 12.7 mm ×2', est: true, note: '經典橢圓形機翼，低速纏鬥性能極佳，不列顛空戰的象徵。',
    paint: { pattern: 4, top: '#4a5236', bot: '#a0a59f', c2: '#72776f', c3: '#4a5236', scale: 0.2, glass: '#34404a', metal: 0.04, gloss: 0.22, band: [7.55, 7.95], bandOn: true, bandCol: '#c3cdb2' },
    st: { hp: 95, vab: 657, vmax: 620, vtab: 420, vt: 400, vc: 380, vr: 120, vs: 145, vcl: 360, aab: 11.5, acc: 9, wb: 34, wh: 14, roll: 135, resp: 6,
      abFuel: 20, abRegen: 15, flareCd: 0, flareDur: 0, detect: 4.0, radar: 0, scan: 0, gunRate: 18, gunDmg: 3.6, ammo: 800, prop: true, bullet: 850 },
    loadout: [],
    build(a) {
      a.prop(-0.1, 0.0, 1.6, 4, 0.3, 0.6);
      a.body([
        { z: 0.35, w: 0.32, h: 0.36 }, { z: 1.2, w: 0.38, h: 0.46, hb: 0.44, n: 2.3 }, { z: 2.8, w: 0.4, h: 0.5, hb: 0.46, n: 2.2 }, { z: 4.0, w: 0.4, h: 0.56, hb: 0.48 },
        { z: 5.2, w: 0.36, h: 0.52, hb: 0.44 }, { z: 7.0, w: 0.24, h: 0.42, hb: 0.36, y: 0.08 }, { z: 8.6, w: 0.12, h: 0.3, hb: 0.22, y: 0.15 }, { z: 9.45, w: 0.04, h: 0.2, hb: 0.1, y: 0.18 },
      ]);
      const ell = (c0, b, zq, t0, xs) => xs.map(x => { const c = Math.max(0.12, c0 * Math.sqrt(Math.max(0, 1 - (x / b) * (x / b)))); return [x, zq - 0.25 * c, zq + 0.75 * c, t0 * c / c0]; });
      a.wing(ell(2.6, 5.62, 3.4, 0.33, [0.36, 1.2, 2.2, 3.1, 3.9, 4.6, 5.1, 5.42, 5.58]), { y: -0.38, dih: 6 });
      a.wing(ell(1.05, 1.62, 8.75, 0.12, [0.12, 0.6, 1.0, 1.35, 1.55]), { y: 0.12 });
      a.fin([[0, 7.9, 9.45, 0.14], [0.6, 8.25, 9.5, 0.12], [1.1, 8.6, 9.45, 0.09], [1.35, 8.95, 9.3, 0.05]], { y: 0.32, accentFrom: 0.95 });
      for (const s of [1, -1]) { a.b.box([1.75 * s, -0.62, 4.1], 0.36, 0.2, 1.0); a.face([1.75 * s, -0.62, 3.59], 0.16, 0.08); }
      a.canopy(4.3, 0.48, 0.3, 0.38, 0.85);
      a.mat(MAT.DARK); for (const s of [1, -1]) for (let i = 0; i < 6; i++) a.b.box([0.39 * s, 0.18, 0.95 + i * 0.24], 0.07, 0.06, 0.12); a.mat(MAT.PAINT);
      for (const s of [1, -1]) { a.gun(2.0 * s, -0.36, 2.8); a.gun(2.7 * s, -0.36, 2.9); }
      a.tip(5.6, 0.2, 3.6); a.tip(-5.6, 0.2, 3.6);
    },
  },
  {
    id: 'zero', era: 'prop', name: '零式艦戰 21 型', en: 'A6M2 ZERO', country: '日本', first: 1939, len: 9.06, span: 12.0,
    gun: '九九式 20 mm ×2 + 九七式 7.7 mm ×2', est: true, note: '極輕的艦載戰鬥機，迴轉半徑最小，但機身脆弱、高速時滾轉變鈍。',
    // early-war scheme after the Tamiya A6M2 sheet (Akagi, Dec 1941): ameiro grey-green all over, black cowling,
    // red command band round the rear fuselage
    paint: { pattern: 0, top: '#b9b59e', bot: '#b2ae97', c2: '#b9b59e', c3: '#b9b59e', scale: 0.3, rad: '#232322', radZ: 1.72, glass: '#3a4752', metal: 0.04, gloss: 0.3,
      band: [5.95, 6.35], bandOn: true, bandCol: '#a32b25',
      marks: [{ wing: [4.45, 3.42, 0.62] }, { side: [4.98, 0.06, 0.5] }], markCol: '#b8241b' },
    st: { hp: 70, vab: 533, vmax: 510, vtab: 370, vt: 355, vc: 320, vr: 110, vs: 125, vcl: 320, aab: 10, acc: 8.5, wb: 38, wh: 11, roll: 120, rollHi: 0.5, resp: 7,
      abFuel: 20, abRegen: 15, flareCd: 0, flareDur: 0, detect: 4.0, radar: 0, scan: 0, gunRate: 18, gunDmg: 3.6, ammo: 700, prop: true, bullet: 820 },
    loadout: [],
    build(a) {
      a.prop(-0.15, 0.04, 1.45, 3, 0.22, 0.45);
      a.loft([{ z: 0.12, w: 0.5, h: 0.5, y: 0.04 }, { z: 0.5, w: 0.6, h: 0.6, y: 0.04 }, { z: 1.7, w: 0.58, h: 0.58, y: 0.04 }], { cap0: false, cap1: false, seg: 22 });
      a.face([0, 0.04, 0.2], 0.48, 0.48);
      a.body([
        { z: 1.6, w: 0.58, h: 0.58, y: 0.04 }, { z: 2.8, w: 0.55, h: 0.6, hb: 0.55, y: 0.04 }, { z: 4.5, w: 0.5, h: 0.58, hb: 0.5, y: 0.05 },
        { z: 6.5, w: 0.34, h: 0.44, hb: 0.38, y: 0.1 }, { z: 8.2, w: 0.16, h: 0.3, hb: 0.22, y: 0.16 }, { z: 9.06, w: 0.04, h: 0.18, hb: 0.1, y: 0.2 },
      ]);
      // long, nearly straight-edged wing with rounded (folding) tips and 6.5 deg dihedral
      a.wing([[0.45, 1.85, 4.35, 0.34], [4.9, 2.75, 4.2, 0.13], [5.55, 3.0, 4.12, 0.09], [5.87, 3.25, 4.02, 0.06], [6.0, 3.55, 3.9, 0.04]], { y: -0.42, dih: 6.5 });
      a.wing([[0.15, 7.62, 8.95, 0.1], [1.95, 8.12, 8.92, 0.06], [2.25, 8.32, 8.86, 0.04], [2.35, 8.55, 8.8, 0.03]], { y: 0.18 });
      a.fin([[0, 7.35, 9.06, 0.12], [0.8, 8.05, 9.06, 0.1], [1.12, 8.42, 8.98, 0.07], [1.26, 8.66, 8.86, 0.04]], { y: 0.3, accentFrom: 0.85 });
      // greenhouse canopy: glass bubble plus the frame hoops (painted like the airframe)
      a.canopy(3.85, 0.5, 0.32, 0.4, 1.2);
      a.mat(MAT.PAINT);
      for (const z of [2.95, 3.3, 3.7, 4.05, 4.45, 4.8]) {
        const t = (z - 3.85) / 1.2, k = Math.sqrt(Math.max(0, 1 - t * t));
        a.b.loft([{ z, w: 0.32 * k + 0.012, h: 0.4 * k + 0.012, hb: 0.05, y: 0.5 }, { z: z + 0.035, w: 0.32 * k + 0.012, h: 0.4 * k + 0.012, hb: 0.05, y: 0.5 }], { cap0: false, cap1: false, seg: 16 });
      }
      a.mat(MAT.DARK);
      for (const s of [1, -1]) {
        a.b.cyl([0.46 * s, -0.04, 1.62], [0.52 * s, -0.12, 2.0], 0.05, 0.045, { seg: 8, cap1: true });    // exhaust stacks
        a.b.cyl([2.35 * s, -0.17, 1.98], [2.35 * s, -0.17, 2.45], 0.032, 0.032, { seg: 8, cap0: true });  // 20 mm cannon barrels
      }
      a.b.box([0, 0.86, 5.18], 0.035, 0.78, 0.09);                                                       // radio mast
      a.b.cyl([0, 1.24, 5.2], [0, 1.47, 8.72], 0.006, 0.006, { seg: 4 });                              // aerial wire to the fin
      a.mat(MAT.GRAY); a.b.cyl([-5.05, 0.1, 2.95], [-5.05, 0.1, 2.5], 0.012, 0.012, { seg: 6 });          // pitot, left wing
      a.mat(MAT.PAINT);
      for (const s of [1, -1]) { a.gun(2.4 * s, -0.36, 2.4); a.gun(0.16 * s, 0.48, 1.0); }
      a.tip(6.0, 0.2, 3.7); a.tip(-6.0, 0.2, 3.7);
    },
  },
  {
    id: 'bf109', era: 'prop', name: 'Bf 109G', en: 'BF 109 G-6', country: '德國', first: 1935, len: 9.02, span: 9.92,
    gun: 'MG 151 20 mm + MG 131 13 mm ×2', est: true, note: '機身窄小、爬升快的德國主力戰鬥機，螺旋槳轂中央藏著一門機砲。',
    paint: { pattern: 2, top: '#5b6168', bot: '#a6b6bf', c2: '#717880', c3: '#4f555b', scale: 0.42, glass: '#34404a', metal: 0.04, gloss: 0.25 },
    st: { hp: 95, vab: 640, vmax: 600, vtab: 450, vt: 425, vc: 400, vr: 110, vs: 165, vcl: 390, aab: 12, acc: 9.5, wb: 30, wh: 15, roll: 150, resp: 6,
      abFuel: 20, abRegen: 15, flareCd: 0, flareDur: 0, detect: 4.0, radar: 0, scan: 0, gunRate: 16, gunDmg: 4.3, ammo: 600, prop: true, bullet: 880 },
    loadout: [],
    build(a) {
      a.prop(-0.1, 0.0, 1.5, 3, 0.3, 0.75);
      a.body([
        { z: 0.3, w: 0.32, h: 0.36 }, { z: 1.2, w: 0.38, h: 0.46, hb: 0.42, n: 2.6 }, { z: 2.8, w: 0.4, h: 0.5, hb: 0.45, n: 2.6 }, { z: 3.8, w: 0.4, h: 0.52, hb: 0.46, n: 2.5 },
        { z: 5.2, w: 0.34, h: 0.46, hb: 0.42, n: 2.8 }, { z: 7.0, w: 0.22, h: 0.38, hb: 0.34, y: 0.05, n: 3 }, { z: 8.5, w: 0.1, h: 0.3, hb: 0.24, y: 0.1 }, { z: 9.0, w: 0.04, h: 0.2, hb: 0.14, y: 0.12 },
      ]);
      a.wing([[0.38, 2.2, 4.15, 0.3], [4.6, 2.8, 3.75, 0.11], [4.9, 3.0, 3.7, 0.07], [4.96, 3.2, 3.6, 0.05]], { y: -0.4, dih: 6.5 });
      a.wing([[0.12, 7.8, 8.9, 0.1], [1.55, 8.25, 8.85, 0.05], [1.65, 8.4, 8.8, 0.04]], { y: 0.55 });
      a.fin([[0, 7.6, 9.0, 0.12], [0.8, 8.0, 9.05, 0.1], [1.05, 8.3, 9.0, 0.07], [1.15, 8.55, 8.85, 0.04]], { y: 0.28, accentFrom: 0.75 });
      a.mat(MAT.DARK); a.b.cyl([-0.42, 0.12, 1.5], [-0.42, 0.12, 2.3], 0.09, 0.08, { seg: 8, cap0: true }); a.mat(MAT.PAINT);
      a.canopy(3.55, 0.42, 0.3, 0.36, 0.85);
      a.mat(MAT.DARK); for (const s of [1, -1]) for (let i = 0; i < 6; i++) a.b.box([0.39 * s, 0.05, 0.95 + i * 0.22], 0.07, 0.05, 0.11); a.mat(MAT.PAINT);
      a.gun(0, 0, -0.6); a.gun(0.16, 0.42, 1.2); a.gun(-0.16, 0.42, 1.2);
      a.tip(4.95, 0.15, 3.5); a.tip(-4.95, 0.15, 3.5);
    },
  },
];

// missile body for the stores on the wing: length, radius by kind; z is the nose
const MSL_DIM = { big: [3.9, 0.19], rad: [3.65, 0.09], ir: [2.9, 0.065] };
function missileShape(b, x, y, z, kind) {
  const [L, r] = MSL_DIM[kind];
  b.mat = MAT.WHITE; b.cyl([x, y, z + r * 2.4], [x, y, z + L], r, r * 0.95, { seg: 8, cap1: true });
  b.mat = MAT.GRAY; b.cyl([x, y, z], [x, y, z + r * 2.4], 0.004, r, { seg: 8 });
  const fs = kind === 'big' ? 0.3 : 0.2, fc = kind === 'big' ? 0.5 : 0.32;
  b.box([x, y, z + L - fc * 0.6], fs * 2 + r * 2, 0.015, fc); b.box([x, y, z + L - fc * 0.6], 0.015, fs * 2 + r * 2, fc);
  if (kind === 'ir') { b.box([x, y, z + 0.45], 0.24, 0.012, 0.14); b.box([x, y, z + 0.45], 0.012, 0.24, 0.14); }
}
// missiles hung under a hi-detail model (same shapes and slot numbering as the procedural builder)
function buildStores(list) {
  const b = new MB(); let nR = 0, nI = 0; const pylR = [], pylI = [], out = [];
  for (const s of list) {
    const isIr = s.k === 'ir', slot = isIr ? 20 + (++nI) : ++nR, [L, r] = MSL_DIM[s.k] || MSL_DIM.rad;
    const ph = s.ph || (s.pylon ? 0.46 : 0); // 'pylon' stores hang 0.46 m below the wing (see tools/hd/build_hd.py)
    if (ph) { b.slot = 0; b.mat = MAT.GRAY; b.box([s.x, s.y + r + ph / 2, s.z + L * 0.48], 0.07, ph + 0.04, L * 0.5); }
    b.slot = slot; missileShape(b, s.x, s.y, s.z, s.k); b.slot = 0;
    (isIr ? pylI : pylR).push([s.x, s.y, s.z + L * 0.5]);
    out.push({ k: s.k in MSL_DIM ? s.k : 'rad', slot, x: s.x, y: s.y, z: s.z, bay: s.bay, tilt: s.tilt });
  }
  return { data: nR + nI ? b.data() : null, pylR, pylI, list: out };
}

// ---- builder context exposed to the definitions ----
function buildAircraftModel(def, fine) {
  const b = new MB(fine);
  const meta = { fine: !!fine, wings: [], fins: [], bodies: [], bones: [null], guns: [], flames: [], tips: [], nR: 0, nI: 0, pylR: [], pylI: [], props: [], stores: [] };
  const a = {
    b, meta,
    mat(m) { b.mat = m; },
    body(st, o = {}) { meta.bodies.push({ st, x: 0 }); b.mat = MAT.PAINT; b.loft(st, Object.assign({ seg: 22 }, o)); },
    loft(st, o = {}) { const m = b.mat; b.mat = o.mat === undefined ? MAT.PAINT : o.mat; b.loft(st, o); b.mat = m; },
    wing(secs, o = {}) { meta.wings.push({ secs, o }); b.mat = MAT.PAINT; b.wing(secs, o); },
    fin(secs, o = {}) { meta.fins.push({ secs, o }); b.mat = MAT.PAINT; b.fin(secs, o); },
    face(c, w, h, sq) { const m = b.mat; b.mat = MAT.BLACK; b.disc(c, w, h, [0, 0, -1], 16, sq || 2); b.mat = m; },
    bone(kind, pivot, axis, side) { meta.bones.push({ kind, pivot, axis, side }); return meta.bones.length - 1; },
    canopy(z, y, rx, ry, rz) {
      if (fine) this.office(z, y, rx, ry, rz);
      b.mat = MAT.GLASS; b.ellipsoid([0, y, z], rx, ry, rz, { lat0: fine ? -0.12 : -0.3, seg: fine ? 36 : 18, rings: fine ? 16 : 8 }); b.mat = MAT.PAINT; },
    // what shows through the canopy: dark tub, ejection seat, pilot, instrument hood, head-up display
    office(z, y, rx, ry, rz) {
      const s = Math.min(1, ry / 0.44), zp = z - rz * 0.1, yb = y - 0.04; b.mat = MAT.BLACK; b.loft([{ z: z - rz * 0.9, w: rx * 0.3, h: 0.02, hb: 0.05, y: yb }, { z: z - rz * 0.45, w: rx * 0.84, h: 0.02, hb: 0.05, y: yb }, { z: z + rz * 0.35, w: rx * 0.88, h: 0.02, hb: 0.05, y: yb }, { z: z + rz * 0.86, w: rx * 0.34, h: 0.02, hb: 0.05, y: yb }], { seg: 14 });
      b.mat = MAT.DARK; b.loft([{ z: zp - 0.98 * s, w: 0.13 * s, h: 0.06 * s, y: yb + 0.05 * s, n: 2.6 }, { z: zp - 0.72 * s, w: 0.24 * s, h: 0.17 * s, hb: 0.12, y: yb + 0.03 * s, n: 2.6 }, { z: zp - 0.52 * s, w: 0.27 * s, h: 0.2 * s, hb: 0.12, y: yb + 0.03 * s, n: 3 }], { seg: 14 });
      b.mat = MAT.SEAT; b.box([0, yb + 0.12 * s, zp + 0.27 * s], 0.4 * s, 0.52 * s, 0.13 * s); b.box([0, yb + 0.31 * s, zp + 0.24 * s], 0.3 * s, 0.17 * s, 0.15 * s);
      b.mat = MAT.SUIT; b.ellipsoid([0, yb + 0.05 * s, zp + 0.06 * s], 0.2 * s, 0.23 * s, 0.15 * s, { seg: 14, rings: 8 }); for (const q of [1, -1]) b.cyl([0.18 * q * s, yb + 0.12 * s, zp + 0.05 * s], [0.13 * q * s, yb - 0.02, zp - 0.36 * s], 0.055 * s, 0.045 * s, { seg: 8 });
      b.mat = MAT.HELMET; b.ellipsoid([0, yb + 0.315 * s, zp + 0.04 * s], 0.108 * s, 0.122 * s, 0.13 * s, { seg: 18, rings: 12 }); b.mat = MAT.BLACK; b.ellipsoid([0, yb + 0.32 * s, zp - 0.045 * s], 0.092 * s, 0.05 * s, 0.062 * s, { seg: 14, rings: 8 }); b.ellipsoid([0, yb + 0.245 * s, zp - 0.075 * s], 0.045 * s, 0.05 * s, 0.05 * s, { seg: 10, rings: 6 }); b.mat = MAT.PAINT;
    },
    nozzle(x, y, z0, r0, r1, len) {
      b.mat = MAT.DARK;
      if (fine) { // overlapping petals outside, a dark liner and the flame holder inside
        const n = 18; for (let i = 0; i < n; i++) { const a = i / n * TAU, w = TAU / n * 0.5, P = (t, r, z) => [x + Math.cos(t) * r, y + Math.sin(t) * r, z], h = [Math.cos(a), Math.sin(a), 0], z1 = z0 + len; for (const [t0, t1, d] of [[a - w * 0.92, a + w * 0.62, 0.012], [a + w * 0.62, a + w * 1.08, 0]]) b.fquad(P(t0, r0 + d, z0), P(t1, r0 + d, z0), P(t1, r1 + d * 0.6, z1), P(t0, r1 + d * 0.6, z1), h); b.fquad(P(a - w, r1, z1), P(a + w, r1, z1), P(a + w, r1 * 0.9, z1 - 0.01), P(a - w, r1 * 0.9, z1 - 0.01), [0, 0, 1]); b.fquad(P(a - w, r1 * 0.9, z1 - 0.01), P(a + w, r1 * 0.9, z1 - 0.01), P(a + w, r1 * 0.78, z0 + len * 0.15), P(a - w, r1 * 0.78, z0 + len * 0.15), vmul(h, -1)); }
        b.cyl([x, y, z0 - 0.03], [x, y, z0 + 0.02], r0 + 0.012, r0 + 0.02, { seg: 18 }); b.mat = MAT.BLACK; b.disc([x, y, z0 + len * 0.16], r1 * 0.8, r1 * 0.8, [0, 0, 1], 24); b.mat = MAT.DARK; for (const q of [0.3, 0.55]) for (let i = 0; i < 20; i++) { const a0 = i / 20 * TAU, a1 = (i + 1) / 20 * TAU, P = (t, r) => [x + Math.cos(t) * r1 * r, y + Math.sin(t) * r1 * r, z0 + len * 0.17]; b.fquad(P(a0, q), P(a1, q), P(a1, q + 0.05), P(a0, q + 0.05), [0, 0, 1]); } b.mat = MAT.PAINT;
        meta.flames.push({ p: [x, y, z0 + len], r: r1 * 0.88 }); return;
      }
      b.cyl([x, y, z0], [x, y, z0 + len], r0, r1, { seg: 16 });
      b.mat = MAT.BLACK; b.disc([x, y, z0 + len - 0.08], r1 * 0.9, r1 * 0.9, [0, 0, 1]); b.mat = MAT.PAINT;
      meta.flames.push({ p: [x, y, z0 + len], r: r1 * 0.88 });
    },
    flame(x, y, z, r, kx, ky) { meta.flames.push({ p: [x, y, z], r, kx, ky }); },
    gun(x, y, z) { meta.guns.push([x, y, z]); },
    tip(x, y, z, bone) { meta.tips.push({ p: [x, y, z], bone: bone || 0 }); },
    rail(x, y, z0, z1) { b.mat = MAT.PAINT; b.box([x, y, (z0 + z1) / 2], 0.1, 0.12, z1 - z0); },
    // kind: 'ir' (short IR missile) / 'rad' / 'big' (radar). Radar slots are 1..20, IR slots 21..40 —
    // the shader hides the first N of each group once they have been fired.
    missile(x, y, z, kind, pylon) {
      const isIr = kind === 'ir', slot = isIr ? 20 + (++meta.nI) : ++meta.nR;
      const [L, r] = MSL_DIM[kind];
      if (pylon) { b.mat = MAT.PAINT; b.slot = 0; b.box([x, y + r + 0.14, z + L * 0.48], 0.07, 0.3, L * 0.5); }
      b.slot = slot; missileShape(b, x, y, z, kind);
      b.slot = 0; b.mat = MAT.PAINT;
      (isIr ? meta.pylI : meta.pylR).push([x, y, z + L * 0.5]);
      meta.stores.push({ k: kind, slot, x, y, z });
    },
    prop(z, y, r, blades, sr, slen) {
      const bi = a.bone('prop', [0, y, z], [0, 0, 1], 0);
      b.bone = bi;
      b.mat = MAT.ACCENT; b.cyl([0, y, z - slen], [0, y, z + 0.05], 0.004, sr, { seg: 14 }); b.cyl([0, y, z + 0.05], [0, y, z + 0.35], sr, sr * 1.02, { seg: 14 });
      b.mat = MAT.PROP;
      for (let i = 0; i < blades; i++) {
        const ang = (i / blades) * TAU, d = [Math.cos(ang), Math.sin(ang), 0], perp = [-Math.sin(ang), Math.cos(ang), 0];
        const secs = [];
        const N = 5;
        for (let k = 0; k <= N; k++) {
          const t = k / N, rho = lerp(sr * 0.7, r, t), chord = lerp(0.26, 0.16, t) * (k === N ? 0.6 : 1), beta = lerp(38, 12, t) * DEG, th = lerp(0.06, 0.025, t);
          const cd = vadd(vmul(perp, Math.cos(beta)), [0, 0, Math.sin(beta)]);
          const td = vnorm(vcross(d, cd));
          const c = [d[0] * rho, y + d[1] * rho, z + 0.02];
          secs.push([vadd(c, vmul(cd, chord / 2)), vadd(c, vmul(td, th / 2)), vsub(c, vmul(cd, chord / 2)), vsub(c, vmul(td, th / 2))]);
        }
        b.sweep(secs);
      }
      b.bone = 0; b.mat = MAT.PAINT;
      meta.props.push({ z, y, r });
    },
  };
  def.build(a);
  // ---- center the model ----
  const arr = b.a;
  let zmin = 1e9, zmax = -1e9;
  for (let i = 0; i < arr.length; i += 9) { if (arr[i + 2] < zmin) zmin = arr[i + 2]; if (arr[i + 2] > zmax) zmax = arr[i + 2]; }
  const shift = def.cg !== undefined ? def.cg : zmin + (zmax - zmin) * 0.52;
  let rad = 0, top = 0;
  for (let i = 0; i < arr.length; i += 9) { arr[i + 2] -= shift; rad = Math.max(rad, Math.hypot(arr[i], arr[i + 1], arr[i + 2])); if (arr[i + 2] > 0 && arr[i + 1] > arr[top + 1]) top = i; }
  const sh = p => [p[0], p[1], p[2] - shift];
  meta.bones = meta.bones.map(bn => bn && Object.assign({}, bn, { pivot: sh(bn.pivot) }));
  meta.guns = meta.guns.map(sh); meta.pylR = meta.pylR.map(sh); meta.pylI = meta.pylI.map(sh);
  meta.flames = meta.flames.map(f => Object.assign({}, f, { p: sh(f.p) }));
  meta.tips = meta.tips.map(t => ({ p: sh(t.p), bone: t.bone }));
  meta.props = meta.props.map(p => ({ z: p.z - shift, y: p.y, r: p.r }));
  meta.stores = meta.stores.map(s => Object.assign({}, s, { z: s.z - shift }));
  meta.shift = shift; meta.radius = rad; meta.length = zmax - zmin; meta.top = [arr[top], arr[top + 1], arr[top + 2]];   // highest point of the rear half: the tip of a fin, place of the strobe light
  meta.data = b.data();
  if (fine) { // glass last: it is blended over what is behind it
    const d = meta.data, out = new Float32Array(d.length); let o = 0; for (const g of [0, 1]) { for (let i = 0; i < d.length; i += 27) if ((d[i + 6] === MAT.GLASS ? 1 : 0) === g) { out.set(d.subarray(i, i + 27), o); o += 27; } if (!g) meta.nOpaque = o / 9; } meta.data = out;
  }
  return meta;
}

function paintUniforms(def, shift) {
  const P = def.paint, f = h => new Float32Array(hexRGB(h));
  return {
    top: f(P.top), bot: f(P.bot), c2: f(P.c2 || P.top), c3: f(P.c3 || P.top), rad: f(P.rad || P.top),
    glass: f(P.glass || '#2f3a44'), bandCol: f(P.bandCol || '#ffffff'),
    pat: new Float32Array([P.pattern || 0, P.scale || 0.3, P.radZ !== undefined ? P.radZ - shift : -999, P.stripes ? 1 : 0]),
    band: new Float32Array([P.band ? P.band[0] - shift : -999, P.band ? P.band[1] - shift : -999, P.bandOn ? 1 : 0, 0]),
    metal: new Float32Array([P.metal || 0.06, P.gloss || 0.32]),
    // insignia: { wing: [x, z, r] } / { side: [z, y, r] } in builder coordinates (z from the nose)
    mk: P.marks ? new Float32Array(Array.from({ length: 16 }, (_, i) => {
      const m = P.marks[i >> 2]; if (!m) return 0;
      const v = m.wing ? [m.wing[0], m.wing[1] - shift, m.wing[2], 1] : [m.side[0] - shift, m.side[1], m.side[2], 2];
      return v[i & 3];
    })) : null,
    mkStyle: P.markStyle === 'roc' ? 1 : 0,
    mkC0: f(P.markCol || '#b5251d'), mkC1: f(P.markCol2 || '#f4f4f0'),
  };
}

// shared generic meshes (built once the GL context exists)
const SHARED = {};
function buildSharedMeshes() {
  // in-flight missile (nose toward -z)
  const mb = new MB();
  mb.mat = MAT.WHITE; mb.cyl([0, 0, -1.3], [0, 0, 1.45], 0.075, 0.07, { seg: 8, cap1: true });
  mb.mat = MAT.GRAY; mb.cyl([0, 0, -1.5], [0, 0, -1.3], 0.004, 0.075, { seg: 8 });
  mb.box([0, 0, 1.2], 0.5, 0.015, 0.36); mb.box([0, 0, 1.2], 0.015, 0.5, 0.36);
  mb.box([0, 0, -0.95], 0.26, 0.012, 0.14); mb.box([0, 0, -0.95], 0.012, 0.26, 0.14);
  SHARED.missile = R.mesh(mb.data(), 'plane');
  SHARED.missilePaint = paintUniforms({ paint: { top: '#d9dad6', bot: '#d9dad6' } }, 0);
  // hull of an afterburner flame: half an ellipsoid along +z with a flat front (unit length and radius, wound outward), its rings closer together at the tip
  const fb = [], seg = 24, rings = 12;
  const ring = k => { const a = Math.max(k, 0) / rings * Math.PI / 2, z = Math.sin(a), r = k < 0 ? 0 : Math.cos(a); return Array.from({ length: seg }, (_, i) => [Math.cos(i / seg * TAU) * r, Math.sin(i / seg * TAU) * r, z]); };
  for (let k = -1; k < rings; k++) { const A = ring(k), B = ring(k + 1); for (let i = 0; i < seg; i++) { const j = (i + 1) % seg; if (k >= 0) fb.push(...A[i], ...A[j], ...B[j]); if (k < rings - 1) fb.push(...A[i], ...B[j], ...B[i]); } }
  SHARED.flame = R.mesh(new Float32Array(fb), 'p3');
  // prop blur disc (unit, in xy plane)
  const db = [];
  for (let i = 0; i < 24; i++) { const t0 = i / 24 * TAU, t1 = (i + 1) / 24 * TAU; db.push(0, 0, 0, Math.cos(t0), Math.sin(t0), 0, Math.cos(t1), Math.sin(t1), 0); }
  SHARED.disc = R.mesh(new Float32Array(db), 'p3');
}

// lazily built GPU models per aircraft type
const AC_MODELS = {};
function acModel(def) {
  let m = AC_MODELS[def.id];
  if (m) return m;
  // types without a hi-detail file (or when those cannot be loaded) get the fine version with a drawn skin
  const own = typeof HD === 'undefined' ? false : HD.off || HD.own[def.id] || HD_IDS.indexOf(def.id) < 0;
  m = buildAircraftModel(def, own);
  m.mesh = R.mesh(m.data, 'plane'); m.mesh.glass = m.nOpaque;
  m.paint = paintUniforms(def, m.shift); if (own && typeof Skins !== 'undefined') m.paint.skin = Skins.make(def, m);
  if (typeof Shape !== 'undefined') Shape.coded(def, m);
  m.data = null; if (own && typeof AO !== 'undefined') AO.plane(m.mesh, m.radius);
  AC_MODELS[def.id] = m;
  return m;
}
const AC_BY_ID = {}; AC_DEFS.forEach((d, i) => { d.index = i; AC_BY_ID[d.id] = d; });

// flight figures in SI units (m/s, rad/s) derived from the km/h / °/s table above
function perfOf(def) {
  if (def.perf) return def.perf;
  const s = def.st, k = 1 / 3.6;
  const P = {
    vab: s.vab * k, vmax: s.vmax * k, vtab: s.vtab * k, vt: s.vt * k, vc: s.vc * k, vr: s.vr * k, vs: s.vs * k, vcl: s.vcl * k,
    aab: s.aab, acc: s.acc, wb: s.wb * DEG, wh: s.wh * DEG, roll: s.roll * DEG, resp: s.resp, yaw: s.wb * 0.45 * DEG,
    abFuel: s.abFuel, abRegen: s.abRegen, flareCd: s.flareCd, flareDur: s.flareDur,
    detect: s.detect * 1000, radar: s.radar * 1000, scan: s.scan * DEG,
  };
  P.lo = Math.max(P.vs * 1.15, P.vc - P.vr / 2); P.hi = P.vc + P.vr / 2;
  P.milClimb = clamp(s.acc / s.aab, 0.45, 0.9);
  def.perf = P;
  return P;
}
for (const d of AC_DEFS) {
  perfOf(d);
  d.wR = null; d.wI = null;
  for (const [id, n] of d.loadout || []) {
    const m = MISSILES[id]; if (!m) continue;
    if (m.type === 'ir') d.wI = { m, n }; else d.wR = { m, n };
  }
  d.loadText = (d.loadout || []).map(([id, n]) => `${n}× ${MISSILES[id].name}`).join('、') || '—';
}
