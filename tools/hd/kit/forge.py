"""Puts the patches of an aircraft together with Blender (as the Python module: pip install bpy), checks them, takes pictures and writes
tools/hd/src/<name>.glb, which build_hd.py turns into the game's format like all the other aircraft."""
import sys, os, math, time
import numpy as np, bpy, bmesh
from mathutils import Vector, bvhtree, kdtree
from . import geom as G, coat as C

SRC = os.environ.get('HD_SRC') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src')   # HD_SRC, HD_OUT: other folders (tools/film/big.sh)


def faces(p):
    """corner indices of the squares of a patch, turned the right way round"""
    m, n = p.P.shape[:2]
    for i in range(m - 1):
        for j in range(n - 1):
            if p.skip is None or not p.skip[i, j]: a, b, c, d = i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1; yield (a, d, c, b) if p.flip else (a, b, c, d)


def check(patches):
    """Every face has to be seen from its front: rays leave its middle in all directions on both sides; if more of them get away
    from the aircraft on the back, the patch is inside out."""
    V, T = [], []
    for p in patches:
        if p.mat == 'glass': continue
        o = len(V); V += p.P.reshape(-1, 3).tolist()
        for f in faces(p): T += [(o + f[0], o + f[1], o + f[2]), (o + f[0], o + f[2], o + f[3])]
    tree = bvhtree.BVHTree.FromPolygons(V, T); g = np.random.default_rng(3); R = g.standard_normal((160, 3)); R /= np.linalg.norm(R, axis=1)[:, None]; bad = []
    for p in patches:
        if p.mat == 'glass': continue
        Q = p.P.reshape(-1, 3); F = list(faces(p)); F = [F[k] for k in np.unique(np.linspace(0, len(F) - 1, 30).astype(int))]; front = back = 0
        for f in F:
            q = Q[list(f)]; n = np.cross(q[2] - q[0], q[3] - q[1]); l = np.linalg.norm(n)
            if l < 1e-8: continue
            n /= l; c = q.mean(0); r = 0
            for d in R:
                s = 1 if d @ n > 0 else -1
                if tree.ray_cast(Vector(c + n * s * .0015), Vector(d), 60)[0] is None: r += s
            front += l * max(r, 0); back += l * max(-r, 0)
        if back > .12 * (front + back) and back > 1e-3: bad.append((p.name, p.obj, round(100 * back / (front + back))))
    print('faces inside out:', bad or 'none'); return bad


def material(name, img=None, clay=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; m.use_backface_culling = True; t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .5; b.inputs['Specular IOR Level'].default_value = .35
    if img is not None: x = t.nodes.new('ShaderNodeTexImage'); x.image = img; t.links.new(x.outputs[0], b.inputs['Base Color'])
    if name == 'glass': b.inputs['Base Color'].default_value = (.12, .15, .16, 1); b.inputs['Alpha'].default_value = .30; b.inputs['Roughness'].default_value = .08; m.surface_render_method = 'BLENDED'
    elif clay:
        g = t.nodes.new('ShaderNodeNewGeometry'); x = t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.inputs[6].default_value = (.42, .45, .48, 1); x.inputs[7].default_value = (1, .04, .04, 1); t.links.new(g.outputs['Backfacing'], x.inputs[0]); t.links.new(x.outputs[2], b.inputs['Base Color'])
    return m


def seams(PL, tol, log=None):
    """Neighbouring patches with different rows along their common edge leave cracks a few millimetres wide between them, through which
    the light shines. Every corner on the edge of a patch that has no partner there is therefore also given to the edge of the patch
    next to it, if that runs past in the same direction less than `tol` metres away: {(patch, i, j): [(t, place), ...]} for the edge i-j"""
    from scipy.spatial import cKDTree
    E, own, vp, vi, vd = [], [], [], [], []
    for k, p in enumerate(PL):
        if p.mat != 'paint': continue
        Q = p.P.reshape(-1, 3); n = {}
        for f in faces(p):
            for i, j in zip(f, f[1:] + f[:1]): e = (min(i, j), max(i, j)); n[e] = n.get(e, 0) + 1
        for (i, j), c in n.items():
            if c > 1 or np.linalg.norm(Q[i] - Q[j]) < 1e-5: continue
            vp += [Q[i], Q[j]]; vi += [(k, i), (k, j)]; d = (Q[j] - Q[i]) / np.linalg.norm(Q[j] - Q[i]); vd += [d, d]
            if p.chart != 'sw': own.append((k, i, j)); E.append((Q[i], Q[j]))          # (small parts only count as partners)
    out = {}
    if not E: return out
    E, vp, vd = np.array(E), np.array(vp), np.array(vd); ids = {q: m for m, q in enumerate(dict.fromkeys(vi))}; at_ = np.array([ids[q] for q in vi]); near = cKDTree(vp).query_ball_point(vp, .0009)
    # corners without a partner, and the edges near them (cut into short pieces to find them)
    n = np.maximum(1, np.ceil(np.linalg.norm(E[:, 1] - E[:, 0], axis=1) / .02)).astype(int); piece = np.repeat(np.arange(len(E)), n); frac = np.concatenate([(np.arange(k) + .5) / k for k in n]); T = cKDTree(E[piece, 0] + (E[piece, 1] - E[piece, 0]) * frac[:, None]); seen = set()
    for q in range(len(vp)):
        k = vi[q][0]
        if PL[k].chart == 'sw' or any(at_[r] != at_[q] for r in near[q]): continue
        best = None
        for m in {int(piece[r]) for r in T.query_ball_point(vp[q], tol + .011)}:
            if own[m][0] == k: continue
            a, b = E[m]; d = b - a; l = np.linalg.norm(d); t = (vp[q] - a) @ d / l ** 2
            if t <= 0 or t >= 1 or abs(d @ vd[q]) < .9 * l: continue
            h = np.linalg.norm(vp[q] - a - d * t)
            if h < tol and (best is None or h < best[0]): best = (h, m, t)
        if best and (vi[q], best[1]) not in seen:
            seen.add((vi[q], best[1])); out.setdefault(own[best[1]], []).append((best[2], vp[q]))
            if log is not None: key = tuple(sorted((PL[k].name, PL[own[best[1]][0]].name))); c = log.setdefault(key, [0, 0]); c[0] += 1; c[1] = max(c[1], best[0] * 1000)
    return out


def assemble(patches, L, mats, tol=0):
    """one mesh per moving part; corners closer than 0.8 mm become one, edges sharper than 38 degrees stay sharp (not the leading edges);
    tol: closes cracks up to this width (see seams)"""
    where = {c.name: (c, D_) for D_, ch in L.values() for c in ch}; objs = {}; total = 0; log = {}
    for p in patches: objs.setdefault(p.obj, []).append(p)
    for name, PL in objs.items():
        V, F, M, U, soft = [], [], [], [], []; used = []; more = seams(PL, tol, log) if tol else {}
        for k, p in enumerate(PL):
            o = len(V); V += [(x, -z, y) for x, y, z in p.P.reshape(-1, 3)]
            if p.mat == 'glass': key = 'glass'; uv = np.zeros((p.P.shape[0] * p.P.shape[1], 2))
            else: c, dens = where[p.chart]; key = c.atlas; uv = C.uv(c, p.UV.reshape(-1, 2), dens)
            if key not in used: used.append(key)
            for f in faces(p):
                g = []
                for i, j in zip(f, f[1:] + f[:1]):
                    g.append(o + i); U.append((uv[i, 0], 1 - uv[i, 1])); q = more.get((k, min(i, j), max(i, j)))
                    if q:          # corners of the patch next to it
                        last = p.P.reshape(-1, 3)[i]
                        for t, (x, y, z) in sorted(q, key=lambda a: a[0], reverse=i > j):
                            if np.linalg.norm(last - (x, y, z)) < .0012: continue
                            last = np.array((x, y, z)); w = uv[min(i, j)] * (1 - t) + uv[max(i, j)] * t; g.append(len(V)); V.append((x, -z, y)); U.append((w[0], 1 - w[1]))
                F.append(g); M.append(used.index(key))
            if 'row0' in p.soft: soft += [(x, -z, y) for x, y, z in p.P[0]]
        me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.polygons.foreach_set('material_index', M); me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array(U, np.float32).ravel())
        for q in used: me.materials.append(mats[q])
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0008); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5); bmesh.ops.triangulate(bm, faces=bm.faces, quad_method='BEAUTY'); bm.to_mesh(me); total += len(bm.faces); bm.free(); me.validate()
        me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(38))
        if soft:
            kd = kdtree.KDTree(len(soft)); [kd.insert(v, i) for i, v in enumerate(soft)]; kd.balance(); on = [kd.find(v.co)[2] < .0012 for v in me.vertices]
            for e in me.edges:
                if e.use_edge_sharp and on[e.vertices[0]] and on[e.vertices[1]]: e.use_edge_sharp = False
        ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); w = ob.modifiers.new('normals', 'WEIGHTED_NORMAL'); w.keep_sharp = True; w.weight = 60
    if log: print(f'{sum(c for c, _ in log.values())} corners added to close cracks:', ', '.join(f'{a}+{b} {c}x{w:.1f}mm' for (a, b), (c, w) in sorted(log.items(), key=lambda q: -q[1][1]) if not (a.endswith('_L') or b.endswith('_L')))[:1500])
    print(f'{total} triangles'); return total


def views(out, specs, samples=int(os.environ.get('SAMPLES', 8)), look=(0, .1, 7)):
    sc = bpy.context.scene; w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; b = w.node_tree.nodes['Background']; b.inputs[0].default_value = (.55, .65, .8, 1); b.inputs[1].default_value = .75
    for e, a, r in ((3.0, .02, (48, 0, -140)), (.8, .5, (150, 0, 30))): s = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); s.data.energy = e; s.data.angle = a; s.rotation_euler = [math.radians(v) for v in r]; sc.collection.objects.link(s)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 3; sc.view_settings.view_transform = 'Standard'
    for v in specs:
        nm, r = v.split(':'); q = [float(x) for x in r.split(',')]; az, el, dist = q[:3]; tx, ty, tz = q[3:6] if len(q) >= 6 else look; a, e = math.radians(az), math.radians(el); d = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
        cam.location = Vector((tx, -tz, ty)) + d * dist; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); cam.data.angle = math.radians(q[6] if len(q) > 6 else 30); sc.render.resolution_x = int(q[7]) if len(q) > 7 else 1300; sc.render.resolution_y = int(q[8]) if len(q) > 8 else 760
        sc.render.filepath = f'{out}_{nm}.png'; bpy.ops.render.render(write_still=True)


def main(argv, name, build, look=(0, .1, 7), tol=0):
    """build() fills geom.PATCHES; tol: closes cracks between patches up to this width in metres. Options: see tools/hd/idf/make.py"""
    flags = {a for a in argv if a in ('--check', '--keep', '--clay', '--blend')}; t = time.time(); build(); patches = G.seal(G.PATCHES); print(f'{len(patches)} patches, {time.time() - t:.1f} s')
    if '--check' in flags: sys.exit(1 if check(patches) else 0)
    L = C.layout(patches); os.makedirs(SRC, exist_ok=True); files = {n: os.path.join(SRC, f'{name}_{n}.png') for n in L}
    if '--clay' not in flags and not ('--keep' in flags and all(os.path.exists(f) for f in files.values())):
        from PIL import Image
        for n, im in C.textures(L).items(): Image.fromarray(im).save(files[n], compress_level=2)
        print(f'textures, {time.time() - t:.1f} s')
    bpy.ops.wm.read_factory_settings(use_empty=True); clay = '--clay' in flags; mats = {n: material(f'{name}_{n}', None if clay else bpy.data.images.load(files[n]), clay) for n in L}; mats['glass'] = material('glass'); assemble(patches, L, mats, tol)
    if '--view' in argv: i = argv.index('--view'); views(argv[i + 1], [a for a in argv[i + 2:] if a not in flags], look=look); print(f'{time.time() - t:.1f} s'); return
    if '--blend' in flags: bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SRC, f'{name}.blend'))
    bpy.ops.export_scene.gltf(filepath=os.path.join(SRC, f'{name}.glb'), export_format='GLB', export_apply=True, export_image_format='AUTO', export_yup=True, export_normals=True, export_texcoords=True, export_animations=False, export_materials='EXPORT'); print(f'{name}.glb, {time.time() - t:.1f} s')
