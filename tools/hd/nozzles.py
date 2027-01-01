"""Fits the exhaust nozzles made with Blender (tools/hd/nozzle) to the finished model files models/<id>.bin: whatever nozzle the model came
with is cut away, the new one goes in its place, once per engine, with a texture of its own.

    python3 tools/hd/nozzle/make.py f16  ->  python3 tools/hd/nozzles.py f16  ->  python3 build.py         (without a name: all of them)

It can be run again at any time: a nozzle fitted earlier is taken out first. Only what was cut away is gone for good (git has the older file).
In the file the petals stand wide open. The game closes them in its vertex shader (GLSL_NOZ in src/15_draw.js), which needs to know the part
each corner belongs to: bone = 100 + part (shape.MOVE, 0 = does not move) + 8 for the right engine; and how brightly it glows in the
afterburner: slot = 1000 + 0..255. meta.noz holds the measures."""
import io, json, os, struct, subprocess, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'nozzle')]
from glb import load_scene, image_bytes
import shape as S

SRC = os.environ.get('HD_SRC') or os.path.join(HERE, 'src'); OUT = os.environ.get('HD_OUT') or os.path.join(HERE, '..', '..', 'models')
# what to cut away, in cylinders round the axis of each engine: (from z aft, radius) in the frame of the game. Triangles that pass through the
# front of the cylinder are cut there. whole: (from z, radius): connected parts that lie inside altogether. dx: the model sits off the centre line
PLAN = {
    'f16': {}, 'f15': {}, 'f14': {}, 'idf': {}, 'f4': {}, 'rafale': {}, 'su27': {}, 'su30': {}, 'm2000': {}, 'typhoon': {},
    'mig21': dict(cut=[(4.9, .398)], whole=[(4.3, .43)]),
}
VERT = np.dtype([('p', '<i2', 3), ('slot', '<i2'), ('n', 'i1', 3), ('bone', 'u1'), ('uv', '<u2', 2)])
GLOW = {'Petal': 0, 'Seal': 0, 'Body': 0, 'Ring': 0, 'Collar': 95, 'Flap': 60, 'Fseal': 60, 'Conv': 90, 'Hot': 110}


def parts(P, I):
    """number of the connected part each triangle belongs to (corners closer than 2 mm count as one)"""
    _, w = np.unique(np.round(P * 500).astype(int), axis=0, return_inverse=True)
    w = w.ravel(); up = np.arange(w.max() + 1)

    def root(a):
        while up[a] != a: up[a] = up[up[a]]; a = up[a]
        return a
    for a, b, c in w[I]:
        a, b, c = root(a), root(b), root(c); up[b] = a; up[c] = a
    return np.array([root(a) for a in range(len(up))])[w][I[:, 0]]


def read(path):
    raw = open(path, 'rb').read(); assert raw[:4] == b'SDM1'; n = struct.unpack('<I', raw[4:8])[0]; H = json.loads(raw[8:8 + n]); body = raw[8 + n:]
    V = np.frombuffer(body, VERT, H['nv']).copy(); I = np.frombuffer(body, '<u4' if H['idx32'] else '<u2', H['ni'], H['ioff']).reshape(-1, 3).astype(np.int64); T = [body[t['off']:t['off'] + t['len']] for t in H['tex']]
    d = dict(P=np.array(H['pc']) + np.array(H['ph']) * V['p'] / 32767.0, N=V['n'] / 127.0, U=np.array(H['uvmin']) + np.array(H['uvrange']) * V['uv'] / 65535.0, S=V['slot'].astype(int), B=V['bone'].astype(int))
    return H, d, I, np.concatenate([np.full(g['count'] // 3, k) for k, g in enumerate(H['groups'])]), T


def write(path, H, d, I, G, T):
    used, k = np.unique(I, return_inverse=True); I = k.reshape(-1, 3); d = {q: v[used] for q, v in d.items()}; o = np.argsort(G, kind='stable'); I, G = I[o], G[o]; at = 0
    for i, g in enumerate(H['groups']): c = int((G == i).sum()) * 3; g['start'], g['count'] = at, c; at += c
    lo, hi = d['P'].min(0), d['P'].max(0); pc, ph = [np.round(x, 5) for x in ((lo + hi) / 2, np.maximum((hi - lo) / 2, 1e-4) + 2e-5)]; u0, u1 = d['U'].min(0), d['U'].max(0); ur = np.maximum(u1 - u0, 1e-6); V = np.zeros(len(used), VERT)
    V['p'] = np.round((d['P'] - pc) / ph * 32767).clip(-32767, 32767); V['slot'] = d['S']; V['n'] = np.round(d['N'] / np.maximum(np.linalg.norm(d['N'], axis=1, keepdims=True), 1e-9) * 127); V['bone'] = d['B']; V['uv'] = np.round((d['U'] - u0) / ur * 65535).clip(0, 65535)
    big = len(V) > 65535; vb = V.tobytes(); ib = I.astype('<u4' if big else '<u2').tobytes(); ib += b'\0' * (-len(ib) % 4); blobs, off = [vb, ib], len(vb) + len(ib)
    for t, b in zip(H['tex'], T): t['off'], t['len'] = off, len(b); b += b'\0' * (-len(b) % 4); off += len(b); blobs.append(b)
    H.update(nv=len(V), ni=int(I.size), idx32=big, vbytes=len(vb), ioff=len(vb), pc=pc.tolist(), ph=ph.tolist(), uvmin=u0.tolist(), uvrange=ur.tolist()); h = json.dumps(H, separators=(',', ':')).encode(); h += b' ' * (-len(h) % 4)
    with open(path, 'wb') as f: f.write(b'SDM1' + struct.pack('<I', len(h)) + h + b''.join(blobs))


def cut(H, d, I, G, axes, plan, lean, z0):
    """the old nozzle goes; the skin of the aircraft ends with a clean edge"""
    glass = np.array([g['mode'] == 2 for g in H['groups']])[G]; gone = np.zeros(len(I), bool); more = {k: [] for k in d}; tri, grp = [], []; n = len(d['P']); part = parts(d['P'], I) if plan.get('whole') else None
    for a in axes:
        r = np.hypot(d['P'][:, 0] - a[0] - lean[0] * (d['P'][:, 2] - z0), d['P'][:, 1] - a[1] - lean[1] * (d['P'][:, 2] - z0)); z = d['P'][:, 2]
        for zf, R in plan.get('whole', ()):
            ok = ((r[I] < R) & (z[I] > zf)).all(1); bad = np.unique(part[~ok]); gone |= ok & ~np.isin(part, bad)
        for zf, R in plan.get('cut', ()):
            z = np.where(np.abs(z - zf) < 6e-4, zf, z)   # corners on the edge of an earlier cut stay as they are
            inside = (r[I].mean(1) < R) & ~glass & ~gone; back = z[I] > zf; gone |= inside & back.all(1)
            for t in np.flatnonzero(inside & back.any(1) & ~back.all(1)):
                gone[t] = True; q = I[t]; out = []
                for i in range(3):
                    u, v = q[i], q[(i + 1) % 3]
                    if z[u] <= zf: out.append(('v', u))
                    if (z[u] <= zf) != (z[v] <= zf): out.append(('c', u, v, (zf - z[u]) / (z[v] - z[u])))
                ids = []
                for o in out:
                    if o[0] == 'v': ids.append(o[1]); continue
                    _, u, v, w = o
                    for k in 'PNU': more[k].append(d[k][u] * (1 - w) + d[k][v] * w)
                    for k in 'SB': more[k].append(d[k][u])
                    ids.append(n + len(more['P']) - 1)
                for i in range(1, len(ids) - 1): tri.append((ids[0], ids[i], ids[i + 1])); grp.append(G[t])
    print(f'  cut away: {int(gone.sum())} triangles, {len(tri)} new ones along the edge'); d = {k: np.concatenate([d[k], np.array(more[k]).reshape(-1, *d[k].shape[1:])]) if more[k] else d[k] for k in d}
    return d, np.concatenate([I[~gone], np.array(tri, np.int64).reshape(-1, 3)]), np.concatenate([G[~gone], np.array(grp, np.int64)])


# Flat nozzles (F-22) are part of the aircraft's own model; build_hd.py has marked their parts. What is missing here: how much each corner inside glows, and the measures.
# z: where the flaps start to turn and their end; y: how far each one moves inwards when the nozzle closes; axes: middle of the exits; (z, glow) along the inside
FLAT = {'f22': dict(z=(5.88, 7.03), y=.07, axes=[(-.626, .181), (.626, .181)], holder=3.72, glow=([3.70, 4.06, 5.53, 5.9, 7.0], [150, 140, 84, 52, 6]))}


def flat(name, path=None):
    path = path or os.path.join(OUT, name + '.bin'); t = FLAT[name]; H, d, I, G, T = read(path); b = d['B'].astype(int).ravel(); k = np.where(b >= 108, b - 108, b - 100); on = b >= 100; ny, z = d['N'].reshape(-1, 3)[:, 1], d['P'].reshape(-1, 3)[:, 2]
    w = np.round(np.interp(z, *t['glow'])); w = np.where((k == 0) | ((k == 6) & (ny < -.3)) | ((k == 7) & (ny > .3)), w, 0); d['S'] = np.where(on, 1000 + w, d['S'].ravel()).reshape(d['S'].shape).astype(d['S'].dtype)
    H['meta']['noz'] = dict(n=1, z=[*t['z'], 0, 0], tip=[t['y'], 0], throat=[0, 0], axes=[list(a) for a in t['axes']], lean=[0, 0], exit=[1, .63], liner=.47, holder=t['holder'], flat=1); write(path, H, d, I, G, T); print(f"  {name}: flat nozzle, {int(on.sum())} corners")


def run(name, path=None):
    path = path or os.path.join(OUT, name + '.bin'); plan, t = PLAN[name], S.T[name]; H, d, I, G, T = read(path); (x0, y0, z0), lean = t['at'], t['lean']
    old = [k for k, g in enumerate(H['groups']) if g['name'].startswith('noz_')]
    if old: tx = {H['groups'][k]['tex'] for k in old}; keep = ~np.isin(G, old); I, G = I[keep], G[keep]; G = G - np.searchsorted(old, G); H['groups'] = [g for k, g in enumerate(H['groups']) if k not in old]; T = [b for k, b in enumerate(T) if k not in tx]; H['tex'] = [q for k, q in enumerate(H['tex']) if k not in tx]
    dx = plan.get('dx', 0); axes = [(dx - x0, y0), (dx + x0, y0)] if x0 else [(0.0, y0)]; d, I, G = cut(H, d, I, G, axes, plan, lean, z0) if plan else (d, I, G)
    glb = os.path.join(SRC, f'noz_{name}.glb')
    if not os.path.exists(glb) or os.path.getmtime(glb) < max(os.path.getmtime(os.path.join(HERE, 'nozzle', f)) for f in ('shape.py', 'paint.py')):   # (these files are not in git)
        subprocess.run([sys.executable, '-B', os.path.join(HERE, 'nozzle', 'make.py'), name], check=True)
    js, binc, prims = load_scene(glb); zf = -t['deep']; new = {k: [] for k in d}; tris, grp = [], []; n = len(d['P']); m0 = len(H['groups'])
    for (ax, ay), side in zip(axes, (0, 1) if len(axes) > 1 else (1,)):
        for p in prims:
            o = p['node'].split('.')[0]; q, nr, tr = p['pos'], p['nor'], p['tri']; w = np.full(len(q), GLOW[o]); r = np.hypot(q[:, 0], q[:, 1]); z = q[:, 2]; f = S.fit(t)['z']; sg = 1 if ax >= 0 else -1
            if o == 'Body' and t.get('shroud') and sg < 0: q, nr, tr = q * [-1, 1, 1], nr * [-1, 1, 1], tr[:, ::-1]   # flat on the side of the other engine
            if o in ('Flap', 'Fseal'): w = np.round(np.interp(z, [f[3], f[1]], [60, 12])).astype(int)
            if o == 'Conv': w = np.round(np.interp(z, [f[2], f[3]], [90, 62])).astype(int)
            if o == 'Hot': w = np.where(r > .955 * t['rl'], np.interp(z, [zf, f[2]], [150, 92]), np.where(z > zf - .10, 255, 150)).round().astype(int)
            tl = t.get('tilt', 0); new['P'].append(q + np.stack([ax + sg * lean[0] * z, ay + lean[1] * z, z0 + tl * q[:, 1]], 1)); new['N'].append(nr + tl * nr[:, [0, 2, 1]] * [0, -1, 1]); new['U'].append(p['uv'][:, :2]); new['S'].append(1000 + w); new['B'].append(np.full(len(q), 100 + S.MOVE.get(o, 0) + 8 * side)); tris.append(tr + n); grp.append(np.full(len(tr), m0 + (o in ('Flap', 'Fseal', 'Conv', 'Hot', 'Collar')))); n += len(q)
    img = Image.open(io.BytesIO(image_bytes(js, binc, js['textures'][js['materials'][prims[0]['mat']]['pbrMetallicRoughness']['baseColorTexture']['index']]['source'])[0])).convert('RGB'); b = io.BytesIO(); img.save(b, 'WEBP', quality=86, method=6); T.append(b.getvalue()); H['tex'].append(dict(off=0, len=0, w=img.width, h=img.height, alpha=False))
    for g in ('noz_out', 'noz_in'): H['groups'].append(dict(start=0, count=0, tex=len(T) - 1, color=[1.0, 1.0, 1.0, 1.0], mode=0, double=False, cutoff=.5, name=g))
    # the glass has to stay the last of the groups
    order = sorted(range(len(H['groups'])), key=lambda k: H['groups'][k]['mode']); G = np.concatenate([G] + grp); H['groups'] = [H['groups'][k] for k in order]; G = np.argsort(order)[G]
    f = S.fit(t); M = H['meta']; ro = t['ro'] - S.EDGE; rd = lambda v: [round(float(x), 4) for x in v]
    M['noz'] = dict(n=t['n'], z=rd(np.array(f['z']) + z0), tip=rd(f['tip']), throat=rd(f['throat']), axes=[rd(a) for a in axes], lean=rd(lean), exit=rd([ro, t['rc'] - S.EDGE]), liner=t['rl'], holder=round(z0 + zf, 4))
    if t.get('turn'): M['noz']['turn'] = round(z0 + t['turn'][0], 4)          # the nozzles swivel round this point of their axes
    M['flames'] = [dict(p=rd([ax + (1 if ax >= 0 else -1) * lean[0] * t['l'], ay + lean[1] * t['l'], z0 + t['l']]), r=round(ro, 4)) for ax, ay in axes]
    d = {k: np.concatenate([d[k]] + new[k]) for k in d}; own = np.array([g['name'].startswith('noz_') for g in H['groups']]); I = np.concatenate([I] + tris); assert (own[G] == (d['B'].ravel()[I[:, 0]] >= 100)).all(), 'parts of the aircraft among those of the nozzle'
    write(path, H, d, I, G, T); print(f"  {name}: {H['nv']} corners, {H['ni'] // 3} triangles, {os.path.getsize(path) / 1e6:.2f} MB, flames {M['flames']}")


if __name__ == '__main__':
    for a in sys.argv[1:] or PLAN: run(a)
