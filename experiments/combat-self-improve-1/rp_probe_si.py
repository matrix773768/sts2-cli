"""Diagnostic replay of one fault with the complete stderr retained."""
from rp_play_si import *
def main(mode,num,index,name):
    g=int(num);row=next(x for x in order(mode,g) if x['entry']==int(index))
    prepare(sources(mode,g))
    raw,trace=request(row)
    y=rt.pre.ask(raw);assert sig(y)==row['root'];rt.slot.write_bytes(packed(raw))
    q=rt.job_for(raw,y)
    try:
        a=arena.battle(q,name);print(a['summary'])
        put(Z/'probe'/f'{index}-{time.time_ns()}.gz',a)
    except Exception:
        b=arena.nv.LAB.bridge
        err=(b.work/'stderr').read_bytes()
        print(atomic(Z/'probe'/f'{index}-{time.time_ns()}.txt',err),err[:330])
        print(traceback.format_exc()[:600])
if __name__=='__main__':main(*sys.argv[1:])
