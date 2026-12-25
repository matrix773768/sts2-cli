"""Cross-check Rust queue inference, input identity and score rounding on the frozen probe."""
from nbase import *
from student_fit import forward_cpu,rust
import numpy as np
def verify(tag):
    d=T/'student/models/M0';f=read(d/'curve.json');j=f['chosen']
    assert j==max(range(len(f['history'])),key=lambda k:f['history'][k]['metrics']['pick_metric'])
    src=d/f'e{j:02d}.gz'
    assert fh(src)==f['history'][j]['weights'] and fh(d/'student.rs')==f['head']
    w=read(src);assert rust(w).encode()==(d/'student.rs').read_bytes()
    assert fh(d/'args.json')==f['args']and read(d/'args.json')['source']==fh(H/'sibling.rs')
    p=T/'roots'/tag;spec=read(p/'lock.json');rows=[];hashes={}
    for i in range(spec['detail']):
        for arm in ('N192m13','N192m16'):
            file=p/'full'/f'{i}-{arm}.gz'
            a=read(file);hashes[file.name]=fh(file)
            z=a['world']['search_log'][0]
            q=z['nplan']['mlp']
            assert 0<=q['ranked']<=q['pulled']<=q['scored']==len(q['trace'])
            for t,r in enumerate(q['trace']):
                assert t==r[0]and len(r[3])==64 and len(r[4])==4 and r[1]
                rows.append(r)
    x=np.asarray([r[3]for r in rows],dtype=np.float32)
    y=np.asarray([r[4]for r in rows],dtype=np.float32)
    with np.errstate(all='raise'):
        v=forward_cpu(np.clip(x,-2000,2000),w)
        delta=np.max(np.abs(y-v))
        assert delta<.001
        a=np.asarray([r[0]for r in rows],dtype=np.float32)
        u=np.clip(v,-8,6)@np.asarray([.57,.30,.09,.04],dtype=np.float32)-.0035*a
        z=np.copysign(np.floor(np.abs(u*256)+.5),u)
        err=np.abs(z-np.asarray([r[5]for r in rows]))
        assert np.max(err)<=1
    out=dict(m0=fh(src),source=f['head'],proof=sig(hashes),rows=len(x),panels=len(hashes),implementation=fh(Path(__file__)),
        max_logit=float(delta),rounding=int(np.count_nonzero(err)),max_score=int(np.max(err)),clipped=int((np.abs(x)>2000).sum()))
    put(p/'cpu-readback.json',out);print(out)
if __name__=='__main__':verify(*sys.argv[1:])
