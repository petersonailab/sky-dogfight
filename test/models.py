"""The model files of the aircraft (models/*.bin), without a browser: nothing missing or in the wrong place after they were converted or got new nozzles.
python3 test/models.py  (1 s)"""
import glob, io, json, os, struct, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); bad = 0
VERT = np.dtype([('p', '<i2', 3), ('slot', '<i2'), ('n', 'i1', 3), ('bone', 'u1'), ('uv', '<u2', 2)]); JETS = 'f15 f16 f14 f4 f22 su27 su30 typhoon rafale m2000 idf mig21'.split()


def check(ok, name, what, more=''):
    global bad
    if not ok: bad += 1; print('FAIL', name, what, more)


for path in sorted(glob.glob(os.path.join(HERE, '..', 'models', '*.bin'))):
    was = bad; n = os.path.basename(path)[:-4]; raw = open(path, 'rb').read(); l = struct.unpack('<I', raw[4:8])[0]; H = json.loads(raw[8:8 + l]); body = raw[8 + l:]; M = H.get('meta', {})
    V = np.frombuffer(body, VERT, H['nv']); I = np.frombuffer(body, '<u4' if H['idx32'] else '<u2', H['ni'], H['ioff']).reshape(-1, 3); G = H['groups']; k = np.concatenate([np.full(g['count'] // 3, i) for i, g in enumerate(G)])
    check(raw[:4] == b'SDM1' and I.max() < H['nv'] and len(k) == len(I), n, 'triangles')
    for t in H['tex']: im = Image.open(io.BytesIO(body[t['off']:t['off'] + t['len']])); check(im.size == (t['w'], t['h']), n, 'texture', im.size)
    if n == 'missiles': print('ok  ', n, len(I), 'triangles'); continue
    P = np.array(H['pc']) + np.array(H['ph']) * V['p'] / 32767; bone = V['bone'][I[:, 0]]; slot = V['slot'][I[:, 0]]; glass = np.array([g['mode'] == 2 for g in G])[k]; own = np.array([g['name'].startswith('noz_') for g in G])[k]
    c = P[I[glass]].reshape(-1, 3)
    if n != 'p51': check(glass.sum() > 40, n, 'no canopy', int(glass.sum())); check(len(c) and np.ptp(c[:, 2]) > .8 and abs(c[:, 0].mean()) < .1, n, 'canopy in the wrong place')   # (the P-51 came without glass)
    check(max(b for b in bone if b < 100) < max(len(M.get('bones') or [None]), 1), n, 'part without a hinge')
    check(((slot >= 1000) == (bone >= 100)).all(), n, 'glow of the nozzle'); check(n not in JETS or (bone >= 100).sum() > 1000, n, 'no nozzle'); f22 = M.get('noz', {}).get('flat')
    if not f22: check((own == (bone >= 100)).all(), n, 'parts of the aircraft among those of the nozzle', int((own != (bone >= 100)).sum()))
    if n in JETS:
        q = P[I[bone >= 100]].reshape(-1, 3); check(len(M['flames']) == len(M['noz']['axes']), n, 'number of engines')
        for f in M['flames']: check(abs(q[:, 2].max() - f['p'][2]) < .4 and np.hypot(q[:, 0] - f['p'][0], q[:, 1] - f['p'][1]).min() < f['r'] * 1.2, n, 'flame beside the nozzle', f)
    print('ok  ' if bad == was else '    ', n, len(I), 'triangles,', int(glass.sum()), 'glass,', int((bone >= 100).sum()), 'nozzle')
print('ALL PASS' if not bad else f'{bad} failed'); sys.exit(bool(bad))
