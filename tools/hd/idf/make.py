"""F-CK-1 Ching-Kuo: builds the model with Blender (as the Python module: pip install bpy) and writes tools/hd/src/idf.glb,
which build_hd.py turns into the game's format like all the other aircraft.

    python3 tools/hd/idf/make.py                         paint the textures, put the parts together, write the .glb
    python3 tools/hd/idf/make.py --check                 only check that no face is turned inside out
    python3 tools/hd/idf/make.py --view out name:az,el,dist[,x,y,z[,fov[,w,h]]] ...     pictures (az 0: from the front, 90: from the right)
    options: --keep (use the textures of the last run)  --clay (no paint; faces seen from behind are red)  --blend (also a .blend file)

shape.py holds the measurements, airframe.py and details.py the parts, paint.py the paint work; ../kit the tools for all of it."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..')]
from kit import forge
import airframe as A, details as D, paint


def build(): A.build(); D.build()


if __name__ == '__main__': forge.main(sys.argv[1:], 'idf', build)
