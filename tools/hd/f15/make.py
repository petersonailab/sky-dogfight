"""F-15EX Eagle II: builds the model with Blender (as the Python module: pip install bpy) and writes tools/hd/src/f15.glb, which build_hd.py
turns into the game's format like all the other aircraft. Usage and options: see tools/hd/idf/make.py

shape.py holds the measurements, airframe.py and details.py the parts, paint.py the paint work; ../kit the tools for all of it."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..')]
from kit import forge, coat
import shape as S, airframe as A, details as D, paint


def build():
    coat.recall(); S._cache.update(coat._body); A.build(); D.build(); coat._body.update(S._cache)          # cross-sections worked out before are used again


if __name__ == '__main__': forge.main(sys.argv[1:], 'f15', build, look=(0, .45, 9.6), tol=.006)
