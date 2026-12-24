"""More places for missiles that are part of a model: copies of such a missile and its pylon at another station of the wing.
Works on the finished file models/<id>.bin, so the original GLB is not needed. A file that has the copies already is left alone.

    python3 tools/hd/twin.py m2000        (afterwards: python3 build.py)

The Mirage 2000-5 comes with one Magic II under each wing, but the game gives it four. The second pair goes to the inner station
of the wing (the model has its attachment points there, x = 2.33 m). build_hd.py runs this again after converting the model.
Two fins of these missiles were not counted as part of them and stayed at the pylon after the launch; `mine` puts that right."""
import json, os, struct, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
VERT = np.dtype([('p', '<i2', 3), ('slot', '<i2'), ('n', 'i1', 3), ('bone', 'u1'), ('uv', '<u2', 2)])
# given for the right wing (x > 0), mirrored for the left one. slot: left missile, the right one is slot + 1; new: the same for the copies
# box: everything of the missile and its pylon lies inside (m, in the frame of the game); move: from there to the new place
PLAN = {'m2000': dict(kind='ir', slot=21, new=23, box=((3.05, -1.21, 0.88), (3.57, -0.555, 4.0)), move=(-0.99, 0.0, -1.0),
                      mine=dict(top=-0.7, out=0.06, tris=20))}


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


def run(name, path=None):
    path = path or os.path.join(HERE, '..', '..', 'models', name + '.bin'); plan = PLAN[name]
    raw = open(path, 'rb').read(); assert raw[:4] == b'SDM1'
    n = struct.unpack('<I', raw[4:8])[0]; H = json.loads(raw[8:8 + n]); body = raw[8 + n:]; places = H['meta']['launch'][plan['kind']]
    if len(places) > 2: print(f'  {name}: has its copies already'); return
    V = np.frombuffer(body, VERT, H['nv']).copy(); I = np.frombuffer(body, '<u4' if H['idx32'] else '<u2', H['ni'], H['ioff']).reshape(-1, 3).astype(np.int64)
    pc, ph = np.array(H['pc']), np.array(H['ph']); P = pc + ph * V['p'] / 32767.0; part = parts(P, I)
    lo, hi = np.array(plan['box'][0]), np.array(plan['box'][1]); M = plan['mine']; copies = []
    for s in (-1, 1):
        a, b = (lo, hi) if s > 0 else (np.array([-hi[0], lo[1], lo[2]]), np.array([-lo[0], hi[1], hi[2]])); sl = plan['slot'] + (s > 0); axis = places[s > 0][0]; mine = []
        near = np.unique(part[((P[I] > a) & (P[I] < b)).all((1, 2))])
        for r in near:
            T = part == r; q = P[I[T]].reshape(-1, 3)
            if not ((q > a).all() and (q < b).all()): continue   # only touches the box: the wing itself
            mine.append(r); v = np.unique(I[T])
            if (V['slot'][v] == 0).all() and T.sum() >= M['tris'] and q[:, 1].max() < M['top'] and np.abs(q[:, 0] - axis).max() > M['out']: V['slot'][v] = sl
        T = np.isin(part, mine); v, k = np.unique(I[T], return_inverse=True); W = V[v].copy(); d = np.array(plan['move']) * (s, 1, 1)
        p = np.round((P[v] + d - pc) / ph * 32767); assert np.abs(p).max() <= 32767, 'outside of the model file\'s range'; W['p'] = p; W['slot'] = np.where(W['slot'] == sl, plan['new'] + (s > 0), 0)
        copies.append((np.nonzero(T)[0], W, k.reshape(-1, 3))); places.append([round(float(c + e), 3) for c, e in zip(places[s > 0], d)])
    # new corners go to the end; the triangles belong to the same groups (textures) as the originals
    base, Vs = len(V), [V]; extra = [[] for _ in H['groups']]; start = np.array([g['start'] // 3 for g in H['groups']])
    for tri, W, k in copies:
        g = np.searchsorted(start, tri, 'right') - 1
        for j in np.unique(g): extra[j].append(k[g == j] + base)
        Vs.append(W); base += len(W)
    out, at = [], 0
    for g, more in zip(H['groups'], extra):
        t = np.concatenate([I[g['start'] // 3:(g['start'] + g['count']) // 3]] + more); g['start'], g['count'] = at, int(t.size); at += int(t.size); out.append(t)
    V2, I2 = np.concatenate(Vs), np.concatenate(out); big = len(V2) > 65535; vb = V2.tobytes(); ib = I2.astype('<u4' if big else '<u2').tobytes(); ib += b'\0' * (-len(ib) % 4)
    blobs, off = [vb, ib], len(vb) + len(ib)
    for t in H['tex']:
        d = body[t['off']:t['off'] + t['len']]; d += b'\0' * (-len(d) % 4); t['off'] = off; off += len(d); blobs.append(d)
    H.update(nv=len(V2), ni=int(I2.size), idx32=big, vbytes=len(vb), ioff=len(vb)); h = json.dumps(H, separators=(',', ':')).encode(); h += b' ' * (-len(h) % 4)
    with open(path, 'wb') as f: f.write(b'SDM1' + struct.pack('<I', len(h)) + h + b''.join(blobs))
    print(f'  {name}: {len(V)} -> {len(V2)} corners, {len(I)} -> {len(I2)} triangles, places {places}')


if __name__ == '__main__':
    for a in sys.argv[1:] or PLAN: run(a)
