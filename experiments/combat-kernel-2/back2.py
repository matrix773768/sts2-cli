"""Only the twelve predesignated fixtures. No new objectives, labels or higher expansion limits."""
from host2 import *
def oldrow(tag,name):
    root=DEEP/tag;f=root/'trees'/(name+'.gz')
    row,=[r for r in read(root/'catalog.json') if r['path']==f.name]
    assert fh(f)==row['sha'];x=read(f)
    board=backroots()[row['i']];assert x['root']==sig(board)
    return row,board,x
def normalize(t):
    if 'sets'not in t:return t['data']
    ids={k:sum(1<<i for i in subset)for subset,k in t['sets']}
    x=t['data'][:];i=0
    def rec():
        nonlocal i
        x[i]=ids[x[i]];w=x[i+1];i+=2
        if not w:i+=1;return
        i+=4
        for _ in range(w-1):
            n=x[i+1];i+=2
            for _ in range(n):rec()
    rec();assert i==len(x)
    return x
def compare(t,u):
    assert all(t[k]==u[k]for k in ('cases','steps','menus','examples'))
    assert normalize(t)==normalize(u)
    assert t['fail']==u['fail']
def run(tag,label,hot='0'):
    p=prepare(tag,label,mode=int(hot),tests=BACK,code=fh(Path(__file__)))
    boot(p);pool,_=panel();summary=[]
    for batch,name in BACK:
        ref='e2'if batch in ('scout','ladders')else'e3'if batch=='extended'else'e4'
        if label.startswith('e')and label!=ref:continue
        info,s,x=oldrow(batch,name)
        b=loadfight(s['row'],pool[s['row']['world_key']])
        y=p/(name+'.gz')
        cfg=dict(eng.P,nshare=True,nticks=True,tx_force=s['force'],
          lesson=dict(x['case'],oracle=True,limit=x['limit'],hot=int(hot),old4=ref=='e2'))
        if not y.exists():
            ticket=cut(b,cfg)
            emit(y,ticket)
        v=read(y);r=head(v);t=r['enumeration']
        assert r['submission']['public']==x['P']['submission']['public']
        compare(x['tree'],t)
        assert not v['world']['por']['counts'][0]
        summary.append(dict(origin=batch,case=name,build=ref,hash=fh(y),cpu=v['cpu'],wall=v['wall'],edges=t['steps'],cases=t['cases'],fail=t['fail'],detail=t.get('detail'),example=t['examples']))
        print(name,t['cases'],t['steps'],t['fail'],round(v['wall'],3),flush=True)
    emit(p/'review.json',summary)
if __name__=='__main__':run(*sys.argv[1:])
