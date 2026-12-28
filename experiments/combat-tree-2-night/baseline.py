"""Read-only reference replay. The D vector is decoded from the frozen host."""
from tnenv import *
from main_tree import *
CASES='30210 4658 21450 27010 3714 22074 21138 16578'.split()
def original(i,a):
    return old(('legacy/' if i in CASES[:2] else 'eval/')+i+'-'+a+'.gz')
def replay():
    assert get('tree1.json')['manifest']==C1
    rows=oldrows()
    out=[]
    with service(Z/'shareTree') as h:
        for i,key in enumerate(CASES):
            r=rows[key]
            arms=['W0','D1','C640']
            for a in arms[i%3:]+arms[:i%3]+(['D2'] if i<2 else []):
                f=f'base/{key}-{a}.gz'
                if not (OUT/f).exists():
                    st=now()
                    v=partial(h,r,a) if a=='W0' else branch(h,r,a)
                    save(f,dict(wall=now()-st,run=v))
                rec=get(f)
                v=rec['run']
                ref=original(key,a)
                d=v['D'][0]
                assert d[:10]==ref['D'][0][:10] and v['F']==ref['F'] and d[18:35]==ref['D'][0][18:35],(key,a)
                if key=='30210':
                    p=old('proofs/30210-'+a+'.gz')
                    assert v.get('O',[])==[x for x in p['O'] if x[0]==0],a
                z=dict(zip(NF,d,strict=True))
                u=z['work']
                out.append(dict(rank=key,arm=a,wall=rec['wall'],**z,
                  ns_per_menu=z['generate']/u,edge_per_menu=z['edges']/u,net_per_call=z['net']/max(1,z['calls'])))
                print(key,a,d[2],round(d[9]/1e9,4),round(d[10]/1e6,2),u,flush=True)
    table('BASE.csv',out)
if __name__=='__main__':replay()
