"""The 60 km arena without pictures: how far apart everybody starts, how soon there is something to fight, where people come back,
whether the AI stays inside, and that a newcomer online is put near the others.  python3 test/arena.py"""
import asyncio, json
from playwright.async_api import async_playwright
JS = r'''() => { const d = window.__df, G = d.Game, W = d.WORLD, out = [], ok = (n, v, x) => out.push([v ? 'ok' : 'FAILED', n, x]); d.Main.frame = () => {}; d.AU.boom = () => {};
  const med = a => a.slice().sort((x, y) => x - y)[a.length >> 1], km = v => +(v / 1000).toFixed(1), foes = p => G.planes.filter(q => q !== p && q.alive && !q.wreck && (!p.team || q.team !== p.team)), near = p => Math.min(1e6, ...foes(p).map(q => q.pos.dist(p.pos)));
  let now = performance.now() + 5000; const run = (o, secs, each) => { G.start('practice', Object.assign({ lim: 999, diff: 1 }, o)); G.brains.set(G.me, new d.Brain(G.me, 1)); G.startedAt = now; if (each.start) each.start(); for (let i = 0; i < secs * 30; i++) { now += 1000 / 30; G.update(1 / 30, now); if (each.step && each.step(i / 30) === true) break; } };
  // --- the start of a round: everybody far enough apart, all near the place of the round
  for (const [era, mode, bots, lo, hi] of [['jet', 'ffa', 1, 12500, 18000], ['jet', 'ffa', 3, 8500, 18000], ['jet', 'ffa', 10, 4500, 18000], ['jet', 'tdm', 9, 9500, 21000], ['prop', 'ffa', 3, 6500, 15000], ['prop', 'tdm', 7, 8000, 18000]]) {
    const D = [], C = []; for (let n = 1; n <= 12; n++) { G.start('practice', { mode, era, bots, lim: 999, diff: 1 }); if (n > 1) G.beginRound(n, performance.now()); for (const p of G.planes) { D.push(near(p)); C.push(Math.hypot(p.pos.x - W.mid.x, p.pos.z - W.mid.z)); } }
    D.sort((a, b) => a - b); ok(`start ${era} ${mode} ${bots + 1} aircraft: nearest enemy`, D[Math.floor(D.length * 0.05)] > lo && D[D.length - 1] < hi, D.map(km).filter((v, i) => i % Math.ceil(D.length / 9) === 0).join(' ') + ' km'); ok('  all near the place of the round', Math.max(...C) < (bots > 9 ? 14500 : 13000), km(Math.max(...C)) + ' km'); }
  // --- every round has another place, the same for everybody, with room to all sides
  { const P = []; for (let n = 1; n <= 40; n++) { W.round(n); P.push([W.mid.x, W.mid.z, W.axis]); } W.round(7); const a = [W.mid.x, W.mid.z, W.axis]; W.round(9); W.round(7);
    ok('places of the rounds', a[0] === W.mid.x && a[2] === W.axis && P.every(p => Math.hypot(p[0], p[1]) <= 14001) && P.slice(1).every((p, i) => Math.hypot(p[0] - P[i][0], p[1] - P[i][1]) > 2500), 'farthest ' + km(Math.max(...P.map(p => Math.hypot(p[0], p[1])))) + ' km from the middle'); }
  // --- fights: how long until the first contact, where people come back, who leaves the arena
  for (const [era, mode, bots, secs, seen] of [['jet', 'ffa', 1, 240, 16], ['jet', 'ffa', 7, 240, 14], ['jet', 'tdm', 9, 240, 16], ['prop', 'ffa', 6, 240, 45]]) {
    let first = 0, shot = 0, back = [], far = 0, kills = 0, away = 0, n = 0; const w = [0, 0, 0, 0], kl = G.killLocal; G.killLocal = function (pl, k, wp, t) { if (pl.alive) { w[wp]++; if (wp < 2) kills++; } return kl.call(G, pl, k, wp, t); }; const sp = G.spawnLocal; G.spawnLocal = function (pl, t) { sp.call(G, pl, t); if (t - G.roundAt > 4000) back.push(near(pl)); };
    run({ era, mode, bots }, secs, { start() { G.beginRound(4, now); }, step(t) { const me = G.me; if (!first && foes(me).some(q => d.W.detects(me, q))) first = t; if (!shot && kills) shot = t; for (const p of G.planes) if (p.alive) { n++; far = Math.max(far, Math.abs(p.pos.x), Math.abs(p.pos.z)); if (near(p) > 25000 && near(p) < 1e6) away++; } } });
    G.killLocal = kl; G.spawnLocal = sp; back.sort((a, b) => a - b);
    ok(`fight ${era} ${mode} ${bots + 1} aircraft: first contact`, first > 0 && first < seen, first.toFixed(0) + ' s, first kill ' + shot.toFixed(0) + ' s, kills per minute ' + (kills / secs * 60).toFixed(1)); ok('  nobody lost at the edge or in the sea', w[3] === 0 && w[2] === 0 && far < W.B + 600, 'farthest ' + km(far) + ' km from the middle, ' + JSON.stringify(w)); ok('  never alone', away / n < 0.03, (away / n * 100).toFixed(1) + ' % of the time nobody within 25 km');
    if (back.length > 3) ok('  back in the fight', med(back) > (era === 'jet' ? 7000 : 4000) && med(back) < 17000 && back[0] > 2500, back.length + ' times, nearest enemy ' + [back[0], med(back), back[back.length - 1]].map(km).join(' / ') + ' km'); }
  // --- a fight near a corner: nobody starts outside, the AI turns back
  { G.start('practice', { mode: 'ffa', era: 'jet', bots: 5, lim: 999, diff: 1 }); G.roundAt = -1e9; G.planes.forEach((p, i) => { p.pos.set(28500 - i * 300, 2500, 28800 - i * 200); G.brains.set(p, new d.Brain(p, 1)); }); const P = []; for (let i = 0; i < 60; i++) { G.spawnLocal(G.me, now); P.push(Math.max(Math.abs(G.me.pos.x), Math.abs(G.me.pos.z))); }
    ok('back near a corner', Math.max(...P) <= W.B - 3990, km(Math.max(...P)) + ' km'); let out_ = 0; const w = [0, 0, 0, 0], kl = G.killLocal; G.killLocal = function (pl, k, wp, t) { if (pl.alive) w[wp]++; return kl.call(G, pl, k, wp, t); };
    for (let i = 0; i < 90 * 30; i++) { now += 1000 / 30; G.update(1 / 30, now); for (const p of G.planes) if (p.alive) out_ = Math.max(out_, Math.abs(p.pos.x) - W.B, Math.abs(p.pos.z) - W.B); } G.killLocal = kl; ok('the AI stays inside', w[3] === 0, 'at most ' + Math.round(out_) + ' m outside'); }
  // --- online: whoever joins is put near the others, wherever the fight has gone; the host stays where it is
  { const N = d.Net, host = N.isHost; G.start('practice', { mode: 'ffa', era: 'jet', bots: 2, lim: 999, diff: 1 }); G.kind = 'online'; for (const b of G.bots) { b.local = false; b.pos.set(21000, 2000, -19000); } const me = G.me, t = performance.now(); G.startedAt = t;
    N.isHost = () => true; G.met = false; me.pos.set(0, 2000, 0); G.meet(t + 500); ok('the host is not moved', me.pos.x === 0, ''); N.isHost = () => false; G.meet(t + 900); const x = near(me); ok('a newcomer starts near the others', x > 6000 && x < 17000 && G.met, km(x) + ' km'); const p = me.pos.clone(); G.meet(t + 1500); ok('only once', p.dist(me.pos) === 0, ''); N.isHost = host; G.kind = 'practice'; }
  return out; }'''


async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch(); pg = await (await b.new_context(viewport={'width': 400, 'height': 300})).new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)[:300])); await pg.goto('http://127.0.0.1:8765/test/game.html'); await pg.wait_for_timeout(900)
        r = await pg.evaluate(JS); [print(*x) for x in r]; print(json.dumps({'failed': sum(x[0] != 'ok' for x in r), 'errors': errs[:5]})); await b.close()
        if errs or any(x[0] != 'ok' for x in r): raise SystemExit(1)

asyncio.run(main())
