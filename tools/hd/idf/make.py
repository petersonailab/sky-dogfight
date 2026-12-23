"""F-CK-1 Ching-Kuo: builds the model with Blender (as the Python module: pip install bpy) and writes tools/hd/src/idf.glb,
which build_hd.py turns into the game's format like all the other aircraft.

    python3 tools/hd/idf/make.py                         paint the textures, put the parts together, write the .glb
    python3 tools/hd/idf/make.py --check                 only check that no face is turned inside out
    python3 tools/hd/idf/make.py --view out name:az,el,dist[,x,y,z[,fov[,w,h]]] ...     pictures (az 0: from the front, 90: from the right)
    options: --keep (use the textures of the last run)  --clay (no paint; faces seen from behind are red)  --blend (also a .blend file)

shape.py holds the measurements, airframe.py and details.py the parts, paint.py the paint work."""
import sys, os, math, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); SRC = os.path.join(HERE, '..', 'src')
import numpy as np, bpy, bmesh
from mathutils import Vector, bvhtree, kdtree
import airframe as A, details as D, paint as P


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


def assemble(patches, L, mats):
    """one mesh per moving part; corners closer than 0.8 mm become one, edges sharper than 38 degrees stay sharp (not the leading edges)"""
    where = {c.name: (c, D_) for D_, ch in L.values() for c in ch}; objs = {}; total = 0
    for p in patches: objs.setdefault(p.obj, []).append(p)
    for name, PL in objs.items():
        V, F, M, U, soft = [], [], [], [], []; used = []
        for p in PL:
            o = len(V); V += [(x, -z, y) for x, y, z in p.P.reshape(-1, 3)]
            if p.mat == 'glass': key = 'glass'; uv = np.zeros((p.P.shape[0] * p.P.shape[1], 2))
            else: c, dens = where[p.chart]; key = c.atlas; uv = P.uv(c, p.UV.reshape(-1, 2), dens)
            if key not in used: used.append(key)
            for f in faces(p): F.append([o + i for i in f]); M.append(used.index(key)); U += [(uv[i, 0], 1 - uv[i, 1]) for i in f]
            if 'row0' in p.soft: soft += [(x, -z, y) for x, y, z in p.P[0]]
        me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.polygons.foreach_set('material_index', M); me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array(U, np.float32).ravel())
        for k in used: me.materials.append(mats[k])
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0008); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5); bmesh.ops.triangulate(bm, faces=bm.faces, quad_method='BEAUTY'); bm.to_mesh(me); total += len(bm.faces); bm.free()
        me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(38))
        if soft:
            kd = kdtree.KDTree(len(soft)); [kd.insert(v, i) for i, v in enumerate(soft)]; kd.balance(); on = [kd.find(v.co)[2] < .0012 for v in me.vertices]
            for e in me.edges:
                if e.use_edge_sharp and on[e.vertices[0]] and on[e.vertices[1]]: e.use_edge_sharp = False
        ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); w = ob.modifiers.new('normals', 'WEIGHTED_NORMAL'); w.keep_sharp = True; w.weight = 60
    print(f'{total} triangles'); return total


def views(out, specs, clay=False, samples=8):
    sc = bpy.context.scene; w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; b = w.node_tree.nodes['Background']; b.inputs[0].default_value = (.55, .65, .8, 1); b.inputs[1].default_value = .75
    for e, a, r in ((3.0, .02, (48, 0, -140)), (.8, .5, (150, 0, 30))): s = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); s.data.energy = e; s.data.angle = a; s.rotation_euler = [math.radians(v) for v in r]; sc.collection.objects.link(s)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 3; sc.view_settings.view_transform = 'Standard'
    for v in specs:
        nm, r = v.split(':'); q = [float(x) for x in r.split(',')]; az, el, dist = q[:3]; tx, ty, tz = q[3:6] if len(q) >= 6 else (0, .1, 7); a, e = math.radians(az), math.radians(el); d = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
        cam.location = Vector((tx, -tz, ty)) + d * dist; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); cam.data.angle = math.radians(q[6] if len(q) > 6 else 30); sc.render.resolution_x = int(q[7]) if len(q) > 7 else 1300; sc.render.resolution_y = int(q[8]) if len(q) > 8 else 760
        sc.render.filepath = f'{out}_{nm}.png'; bpy.ops.render.render(write_still=True)


def main(argv):
    flags = {a for a in argv if a in ('--check', '--keep', '--clay', '--blend')}; t = time.time(); A.build(); D.build(); patches = list(A.PATCHES); print(f'{len(patches)} patches, {time.time() - t:.1f} s')
    if '--check' in flags: sys.exit(1 if check(patches) else 0)
    L = P.layout(patches); os.makedirs(SRC, exist_ok=True); files = {n: os.path.join(SRC, f'idf_{n}.png') for n in L}
    if '--clay' not in flags and not ('--keep' in flags and all(os.path.exists(f) for f in files.values())):
        from PIL import Image
        for n, im in P.textures(L).items(): Image.fromarray(im).save(files[n], compress_level=2)
        print(f'textures, {time.time() - t:.1f} s')
    bpy.ops.wm.read_factory_settings(use_empty=True); clay = '--clay' in flags; mats = {n: material('idf_' + n, None if clay else bpy.data.images.load(files[n]), clay) for n in L}; mats['glass'] = material('glass'); assemble(patches, L, mats)
    if '--view' in argv: i = argv.index('--view'); views(argv[i + 1], [a for a in argv[i + 2:] if a not in flags]); print(f'{time.time() - t:.1f} s'); return
    if '--blend' in flags: bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SRC, 'idf.blend'))
    bpy.ops.export_scene.gltf(filepath=os.path.join(SRC, 'idf.glb'), export_format='GLB', export_apply=True, export_image_format='AUTO', export_yup=True, export_normals=True, export_texcoords=True, export_animations=False, export_materials='EXPORT'); print(f'idf.glb, {time.time() - t:.1f} s')


if __name__ == '__main__': main(sys.argv[1:])
