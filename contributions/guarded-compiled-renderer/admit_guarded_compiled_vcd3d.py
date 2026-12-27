"""Tiny explicit entry guard for the preserved tested compressed implementation."""
from guarded_compiled_vcd3d_exact_shards import render_vcd3d_guarded as _render

def render_vcd3d_guarded(**kwargs):
    if not __debug__:
        raise RuntimeError('exact existing index parser requires assertions enabled (do not use Python -O)')
    kwargs=dict(kwargs)
    kwargs['expected_batches']=tuple({'shape':tuple(b['shape']),'sha':str(b['sha']),'n':b['n']} for b in kwargs['expected_batches'])
    return _render(**kwargs)
