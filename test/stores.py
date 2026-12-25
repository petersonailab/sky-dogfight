"""Are the missiles where they belong? No pictures, about 40 s (most of it: loading the models).

python3 test/stores.py            detailed models        python3 test/stores.py coded      the models made by the program

- every missile a type carries has a place of its own, close to the wing, the body or its pylon (measured on the model files)
- whatever way a player comes into another aircraft (take-off, shot down, new round, changed in flight, another player's
  aircraft over the network), the missiles hang at the places of THAT aircraft, in the first picture already
- fired one after another, each leaves from where it hung; when they come back, each is at its old place again
Needs the web server on port 8765 like the other tests."""
import asyncio, json, os, struct, sys
import numpy as np
from playwright.async_api import async_playwright
CODED = 'coded' in sys.argv; HERE = os.path.dirname(os.path.abspath(__file__)); BAD = []
VERT = np.dtype([('p', '<i2', 3), ('slot', '<i2'), ('n', 'i1', 3), ('bone', 'u1'), ('uv', '<u2', 2)])
DIM = {'big': (3.9, 0.19), 'rad': (3.65, 0.09), 'ir': (2.9, 0.065)}

JS = r'''async coded => { const d = window.__df, G = d.Game, UI = d.UI, W = d.W, wait = f => new Promise(r => { const q = () => (f() ? r() : setTimeout(q, 30)); q(); }), jets = d.AC_DEFS.filter(a => a.era === 'jet'), ids = jets.map(a => a.id), out = {}; d.GFX.most = () => 0.05;
  if (!coded) { for (const i of ids) d.HD.want(i, false); const t0 = Date.now(); await wait(() => ids.every(i => d.HD.models[i]) && d.HD.models.missiles || Date.now() - t0 > 70000); }
  const F = d.Main.frame; d.Main.frame = () => {}; UI.prefs.acJet = 'idf'; UI.setEra('jet'); UI.prefs.pBots = 0; UI.prefs.pMode = 'ffa'; document.getElementById('tabPractice').click(); document.getElementById('goBtn').click(); await wait(() => G.active);
  let now = performance.now(); const me = G.me, step = (n = 1, dt = 1 / 60) => { for (let i = 0; i < n; i++) { now += dt * 1000; G.update(dt, now); } }, place = [];
  // the places as the game draws them, against the places of the model that belongs to this type
  const model = p => d.HD.models[p.def.id] || p.model, list = p => { const m = model(p); return m.storeList || m.stores || []; };
  const right = p => { p.storeInstances(); const L = list(p), si = p.si; if (p.hd !== (d.HD.models[p.def.id] || null)) return 'model of another type'; if (p.vm !== (p.hd ? p.hd.vm : p.model)) return 'places of another type'; if (!si) return coded ? '' : 'no missiles'; if (si.length !== L.length) return si.length + ' missiles instead of ' + L.length; const b = si.find((s, i) => s.slot !== L[i].slot || Math.abs(s.M[12] - L[i].x) > 1e-3 || Math.abs(s.M[14] - s.hm.len / 2 - L[i].z) > 1e-3); return b ? 'slot ' + b.slot + ' is somewhere else' : ''; };
  const pick = def => { UI.prefs.acJet = def.id; G.pendingAc = def; }, bad = [], way = (name, p) => { const r = right(p) || (p.look.firedR || p.look.firedI ? 'not all missiles shown' : '') || (Math.hypot(p.modelM[12] - p.pos.x, p.modelM[13] - p.pos.y, p.modelM[14] - p.pos.z) > 1e-2 ? 'drawn at the old place' : ''); if (r) bad.push(name + ' ' + p.def.id + ': ' + r); };
  let last = jets[0], n = 0;
  for (const a of jets) for (const b of jets) if (a !== b) { n++;
    pick(a); G.spawnLocal(me, now); step(1); way('changed in flight', me);
    pick(b); me.mR = me.mI = 0; const rl = G.roundLogic; G.roundLogic = t => { G.roundLogic = rl; G.beginRound(G.round + 1, t); }; step(1); way('new round, before in ' + a.id, me); }
  for (const a of jets) { pick(a); G.killLocal(me, null, 0, now); me.respawnAt = 0; me.wreck = null; UI.launch(); for (let i = 0; i < 60 && !me.alive; i++) step(1); way('shot down', me); }
  const far = new d.Plane({ key: 'far.0', owner: 'far', idx: 0, local: false, name: 'x', ac: jets[0] }); G.addPlane(far); far.alive = true;
  for (const a of jets.concat(jets[0])) { far.setAircraft(a); far.mR = a.wR ? a.wR.n : 0; far.mI = a.wI ? a.wI.n : 0; far.applySnap(3000, 2000, 0, 0, 0, 0, 1, 0, 0, -200, now, now); const r = right(far); if (r) bad.push('over the network ' + a.id + ': ' + r); step(1); far.lastSeen = now; } G.removePlane(far);
  out.ways = [n * 2 + jets.length * 2 + 1, bad.slice(0, 12), bad.length];
  // one after another away and back again, with the game's own clock
  const hung = p => { const L = p.look, si = p.storeInstances() || [], v = si.filter(s => (s.ir ? s.slot - 20 > L.firedI : s.slot > L.firedR)).map(s => s.slot + ':' + [12, 13, 14].map(k => s.M[k].toFixed(3)).join(',')); return v.join(' '); };
  out.types = {};
  for (const a of jets) { pick(a); G.spawnLocal(me, now); step(1); const e = [], vm = me.vm, full = hung(me), P = { r: vm.pylR, i: vm.pylI }, w = { r: a.wR, i: a.wI }, off = [];
    for (const k of ['r', 'i']) { if (!w[k]) continue; if (P[k].length !== w[k].n) e.push((k === 'r' ? 'radar' : 'infrared') + ' missiles: ' + w[k].n + ', places: ' + P[k].length);
      for (let i = 0; i < w[k].n; i++) { me.wsel = k === 'r' ? 'rad' : 'ir'; me.mslCd = 0; const si = me.storeInstances() || [], it = si.find(s => s.slot === (k === 'r' ? 1 : 21) + i), m = W.fire(me, now); if (!m) { e.push('did not fire ' + k + i); break; }
        const p = a.bays ? new d.V3(...P[k][i]) : m.pos.clone().sub(me.pos).irot(me.q), h = it ? [it.M[12], it.M[13], it.M[14]] : P[k][i] || [99, 0, 0]; off.push(Math.hypot(p.x - h[0], p.y - h[1], p.z - h[2])); m.alive = false; } }
    if (me.mR || me.mI) e.push('still ' + (me.mR + me.mI) + ' left'); step(1); if (hung(me) !== '') e.push('fired missiles still hang there: ' + hung(me)); W.missiles.length = 0;
    const back = [], want = (a.wR ? a.wR.n : 0) + (a.wI ? a.wI.n : 0); let t = 0, prev = 0; while (t < 80 && me.mR + me.mI < want) { me.pos.y = 3000; step(1, 0.1); t += 0.1; const c = hung(me).split(' ').filter(Boolean), si = me.storeInstances() || [], L = me.look, all = si.filter(s => (s.ir ? s.slot - 20 > L.firedI : s.slot > L.firedR)).length; if (c.some(s => !full.split(' ').includes(s))) { e.push('came back at another place: ' + c.find(s => !full.split(' ').includes(s))); break; } if (me.mR + me.mI !== prev) { prev = me.mR + me.mI; back.push(prev); } }
    if (hung(me) !== full) e.push('after reloading: ' + hung(me) + ' instead of ' + full); if (me.mR + me.mI !== want) e.push('not reloaded: ' + me.mR + '+' + me.mI);
    out.types[a.id] = { n: want, off: +Math.max(...off).toFixed(3), s: +t.toFixed(1), errors: e }; }
  return out; }'''


def geometry():
    """The model files themselves: between each missile and the aircraft there may be nothing, a rail or a pylon."""
    for name, (nr, ni) in dict(f16=(4, 2), f22=(6, 2), f15=(6, 4), f14=(4, 4), f4=(4, 4), su27=(4, 4), su30=(6, 4), typhoon=(4, 4), rafale=(0, 8), m2000=(4, 4), idf=(4, 2), mig21=(2, 2)).items():
        b = open(os.path.join(HERE, '..', 'models', name + '.bin'), 'rb').read(); n = struct.unpack('<I', b[4:8])[0]; H = json.loads(b[8:8 + n]); B = b[8 + n:]; M = H['meta']
        V = np.frombuffer(B, VERT, H['nv']); I = np.frombuffer(B, '<u4' if H['idx32'] else '<u2', H['ni'], H['ioff']).reshape(-1, 3); P = np.array(H['pc']) + np.array(H['ph']) * V['p'] / 32767
        body = P[I[(V['slot'][I] == 0).all(1)]]; w = np.array([(i / 6, j / 6, 1 - (i + j) / 6) for i in range(7) for j in range(7 - i)])
        def near(x, y, z):   # distance from this point to the skin of the aircraft
            q = np.array((x, y, z)); T = body[(body.min(1) < q + 0.8).all(1) & (body.max(1) > q - 0.8).all(1)]; return np.linalg.norm(np.einsum('kj,tjc->tkc', w, T) - q, axis=2).min() if len(T) else 9
        got = {'rad': 0, 'ir': 0}; gaps = []
        for s in M['stores']:
            L, r = DIM[s['k']]; k = 'ir' if s['k'] == 'ir' else 'rad'; got[k] += 1; g = min(near(s['x'], s['y'], s['z'] + L * f) for f in np.linspace(0.3, 0.7, 13)) - r; ph = s.get('ph') or (0.46 if s.get('pylon') else 0); gaps.append(round(float(g - ph), 2))
        for k, base in (('rad', 0), ('ir', 20)):   # missiles that belong to the model: is there one at each launch place?
            for i, q in enumerate(M['launch'][k]):
                got[k] += 1; m = V['slot'] == base + i + 1
                if not m.any(): BAD.append(f'{name}: no missile at launch place {q}'); continue
                box = P[m]; mid = (box.min(0) + box.max(0)) / 2
                if abs(mid[0] - q[0]) > 0.05 or abs(mid[2] - q[2]) > 0.12: BAD.append(f'{name}: missile at {mid.round(2)}, launch place {q}')
                gaps.append(round(float(min(near(q[0], q[1], q[2] + f) for f in np.linspace(-0.6, 0.6, 13)) - 0.08), 2))
        if (got['rad'], got['ir']) != (nr, ni): BAD.append(f'{name}: places {got}, missiles {nr} + {ni}')
        far = [g for g in gaps if not -0.12 < g < 0.12] if not M.get('internal') else []
        if far: BAD.append(f'{name}: a gap of {far} m between missile and aircraft')
        print(f"  {name:8} {got['rad']} radar, {got['ir']} infrared, gaps {gaps if not M.get('internal') else 'inside the bays'}")


async def main():
    if not CODED: print('places measured on the model files'); geometry()
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']); pg = await b.new_page(viewport={'width': 320, 'height': 180}); pg.on('pageerror', lambda e: BAD.append('script error ' + str(e)[:300]))
        await pg.goto('http://127.0.0.1:8765/test/game.html' + ('?lowpoly' if CODED else '')); await pg.wait_for_function('window.__df && __df.Env.volReady', timeout=60000)
        R = await pg.evaluate(JS, CODED); await b.close()
    n, bad, k = R['ways']; print(f'{n} changes of aircraft, {k} wrong'); BAD.extend(bad)
    for t, r in R['types'].items():
        print(f"  {t:8} {r['n']} missiles fired and back after {r['s']} s, left {r['off']} m from where they hung", '' if not r['errors'] else 'FAIL ' + '; '.join(r['errors'])); BAD.extend(t + ': ' + e for e in r['errors'])
        if r['off'] > 0.03: BAD.append(f"{t}: a missile starts {r['off']} m from its place")
    print('ok' if not BAD else 'FAIL\n  ' + '\n  '.join(BAD)); sys.exit(1 if BAD else 0)
asyncio.run(main())
