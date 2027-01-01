"""(first version: only the layout of the charts)"""
import os, hashlib
import shape as S
from kit import coat, geom
from kit.coat import rgb
GREY = rgb('8d99a2')
COLOURS = dict(black='17181a', cockpit='4d5357', console='2b2d30', seat='2a2c2e', cushion='3a4438', suit='4c5440', glove='7d7a62', helmet='9b9fa0', visor='1a1c20', mask='1e1f21', metal='8b8d8e', light_l='c8261c', light_r='1fa04a', light_w='d8dadc', dark='303335', rail='6f777d', white='d5d8d8', probe='7f888d', yellow='d8b424', harness='545a48', boot='1c1c1c',
               skin='8d99a2', frame='8d99a2', belly='8a959e', lens='14181c', red='a8322a', pod='8d99a2', tip='7f8480', rubber='26282a', steel='8f8c86', bronze='7a6a50', ochre='a98a4c', strap='2f5a52', burnt='5b4a3c', screen='0d2a24', hud='20303a')
def paint(ch):
    if ch.name == 'sw': coat.swatches(ch)
    else: ch.col[:] = GREY
coat.setup(atlas={'body': ('front', 'top', 'low', 'plate', 'rear', 'sw', 'dark', 'skin'), 'wing': None}, dens=dict(ductin=.30, fan=.6, sw=1.6, dark=.2, skin=.4, rear=.6), paint=paint, outline=S.outline, colours=COLOURS, joints=.1, gaps=.3, store=os.path.join(os.path.dirname(os.path.abspath(__file__)), '../src/typhoon_sections.pkl'), mark=hashlib.md5(open(S.__file__, 'rb').read() + open(geom.__file__, 'rb').read()).hexdigest())
