import os
from kit import coat
import shape as S
def paint(ch): ch.col[:] = .5
import hashlib
from kit import geom
from kit.bits import SW
HERE = os.path.dirname(os.path.abspath(__file__))
C = dict(black=.03, cockpit=.16, console=.12, seat=.10, cushion=.12, suit=.20, helmet=.4, glass=.1)
coat.setup(atlas={'t1': None}, dens={}, paint=paint, outline=S.outline, colours={k: (C.get(k, .4),) * 3 for k in SW}, joints=.3, store=os.path.join(HERE, '..', 'src', 'f16_sections.pkl'), mark=hashlib.md5(b''.join(open(f, 'rb').read() for f in (S.__file__, geom.__file__))).hexdigest())
