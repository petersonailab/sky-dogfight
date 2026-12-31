"""(first version: only the layout of the charts)"""
import os, hashlib
import shape as S
from kit import coat
from kit.coat import rgb
GREY = rgb('9aa3a8')
def paint(ch): ch.col[:] = GREY
coat.setup(atlas={'body': ('front', 'top', 'low', 'plate', 'rear', 'sw', 'dark', 'skin'), 'wing': None}, dens=dict(ductin=.30, fan=.6, sw=1.6, dark=.2, skin=.4, rear=.6), paint=paint, outline=S.outline, colours={}, joints=.1, gaps=.3)
