"""Builds the Su-30SM with Blender (tools/hd/kit/forge.py, airframe.py, details.py), paints it (paint.py) and writes tools/hd/src/su30.glb, which build_hd.py
turns into models/su30.bin. Each file starts from the one of the same name in tools/hd/su27. The engine nozzles are fitted by build_hd.py (tools/hd/nozzles.py).

    pip install bpy opencv-python-headless scipy contourpy pillow
    python3 tools/hd/su30/make.py [--keep] [--clay] [--check] [--blend] [--view PREFIX NAME:AZ,EL,DIST[,X,Y,Z[,FOV[,W,H]]] ...]

The options are the same as in tools/hd/idf/make.py. HD_DRAFT=1 paints the textures at half the size (for a quick look)."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..')]
from kit import forge, coat
import shape as S, airframe as A
import details as D, paint


def build():
    coat.recall(); S._cache.update(coat._body); A.build(); D.build()
    coat._body.update(S._cache); coat.keep()          # cross-sections worked out before are used again


if __name__ == '__main__': forge.main(sys.argv[1:], 'su30', build, look=(0, .3, 10.9), tol=.009)
