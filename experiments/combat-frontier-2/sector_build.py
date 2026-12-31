"""Isolated projection variant. The original T comparison still runs first."""
from native_ext import *
def extend(s):
    v=combo(s).decode()
    v=once(v,'trade(b,damage,damage*price)','focus_trade(b,a,damage,price)')
    return (v+'\n'+(E/'sector.rs').read_text('utf8')).encode()
def generate(tag):
    assert tag.startswith('g')
    src=source(tag).decode()
    watch=src[src.index('fn watch_fr('):src.index('fn price_fr(')]
    watch=once(watch,'watch_fr(','watch_split(')
    watch=once(watch,'steps:&mut usize)','steps:&mut usize,sp:&mut [Vec<por::combo::Projection>])')
    watch=once(watch,'out[gap-1]=por::combo::supply(v)','''out[gap-1]=por::combo::supply(v);
                if let Some(x)=por::combo::forecast(v){sp[gap-1].push(x)}''')
    return (src+'\n'+watch).encode()
if __name__=='__main__':
    nb.overlay=host_overlay;nb.paint=generate;nb.combo=extend;nb.make(sys.argv[1])
