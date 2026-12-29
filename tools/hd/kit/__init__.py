"""Shared tools for the aircraft made for this game with Blender (tools/hd/idf, tools/hd/f14 ...): geom.py shapes, bits.py small parts, coat.py paint, forge.py assembly."""
import os


def like(aircraft, module, end='\nif __name__'):
    """The code of a file of another aircraft up to the text `end`, for exec() at the top of the same file of a close relative (the Su-30 is built this way
    from the Su-27): what the relative defines afterwards replaces the parts that differ, also for the functions taken over."""
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', aircraft, module + '.py'); s = open(f, encoding='utf-8').read(); assert end in s or module in ('airframe', 'details'), f
    return compile(s.split(end)[0], f, 'exec')
