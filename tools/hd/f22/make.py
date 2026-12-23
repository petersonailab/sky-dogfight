"""F-22A Raptor: builds the model with Blender (as the Python module: pip install bpy) and writes tools/hd/src/f22.glb, which build_hd.py turns
into the game's format like all the other aircraft. Usage and options: see tools/hd/idf/make.py; --open shows the weapon bays open (for pictures).

shape.py holds the measurements, airframe.py, bays.py and details.py the parts, paint.py the paint work; ../kit the tools for all of it."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..')]
from kit import forge, coat
import shape as S, airframe as A, bays, details, paint


def build():
    coat.recall(); S._cache.update(coat._body); A.build(); bays.build(); details.build(); coat._body.update(S._cache)          # cross-sections worked out before are used again
    if '--open' in sys.argv: bays.pose()


if __name__ == '__main__': forge.main([a for a in sys.argv[1:] if a != '--open'], 'f22', build, look=(0, .1, 9.8), tol=.009)
