"""Builds the exhaust nozzle of one type of aircraft and writes tools/hd/src/noz_<id>.glb; tools/hd/nozzles.py then fits it to the aircraft.

    python3 tools/hd/nozzle/make.py f15 [--closed 0..1] [--turn up,side: degrees, for nozzles that swivel] [the options of tools/hd/idf/make.py: --clay, --keep, --view prefix name:az,el,distance ...]"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), HERE]
import shape, paint
from kit import forge

if __name__ == '__main__':
    a = sys.argv[1:]; name = a.pop(0); k, v = 0.0, (0, 0)
    if '--closed' in a: i = a.index('--closed'); k = float(a[i + 1]); del a[i:i + 2]
    if '--turn' in a: i = a.index('--turn'); v = [float(q) for q in a[i + 1].split(',')]; del a[i:i + 2]
    paint.setup(name); forge.main(a, 'noz_' + name, lambda: shape.build(name, k, v), look=(0, 0, .3))
