"""Bind only the public F7 request stream. Host and outputs always go to F8."""
from lab8 import *
sys.path.insert(0,str(F7))
import hub7 as h
h.H=h.old.HOST=h.host5.HOST=h.host6.HOST=h.clk.H=H
h.W=h.old.W=h.host5.W=h.host6.W=h.clk.W=W
h.D=h.old.D=D
h.guard=guard
import f7_projector as f7,tactical7 as ad
sys.path.insert(0,str(E))
def install():
    p=Z/'clean/cold7'
    assert digest(p/'f5.exe')==get(p/'pin.json')['sha']
    for k in ('f5.exe','input.json','pin.json'):put(H/'build/f8'/k,(p/k).read_bytes())
def start():
    # Extend the host's permanent isolation to the last experiment.
    original=h.host5.Fence.hook
    deny=[os.path.normcase(str(k)+os.sep)for k in (Y,Z)]
    def wrapper(self,event,args):
        if event=='open'and type(args[0])is str and os.path.normcase(os.path.abspath(args[0])).startswith(tuple(deny)):
            self.fail('history')
        return original(self,event,args)
    h.host5.Fence.hook=wrapper
    return f7.launch('f8')
def subset(part,n=0):
    d=get(D/'BASE.json')['plan']
    src=board('hard')if part in ('lab','reserve','pilot')else board('safety')
    if part in ('pilot','lab','reserve'):
        src=[(r,b)for r,b in src if r['donor']in d['lab'if part=='pilot'else part]]
        if part=='pilot':return [next((r,b)for r,b in src if r['cell']==c) for c in CELLS]
    elif part=='case':return [(r,b)for r,b in src if r['id']=='w1252Boss']
    else:assert part=='held'
    return src[:int(n)or None]
def capture(data):
    orig=ad.aggregate
    def wrapped(job,msg,words,lane):
        if job['depth']==1:
            data.append([[dict(hp=y['hp'],bound=y.get('bound'))for y in world]for world in msg['columns']])
        return orig(job,msg,words,lane)
    ad.aggregate=wrapped
    return orig
def scout(tag,part='pilot',n='0'):
    assert tag.isidentifier()and not(W/tag).exists()
    group=subset(part,n)
    assert part!='held'
    study=get(R/'docs/combat-frontier-7/FROZEN.json')['plan']['versions']
    import truth7
    data=[]
    tic=tick(tag,True)
    with closing(start())as e:
        for j,(r,b)in enumerate(group):
            for m in (['Fast','Plan']if part=='pilot'else ['Plan']):
                cfg=f7.version(m);assert cfg==study[m]
                if part=='pilot':
                    plain=e.run(b,cfg)
                    ref=h.sig(truth7.semantic(dict(case=r,b=b,result=plain,mode=m,cfg=e.opts)))
                data.clear();orig=capture(data)
                try:x=e.run(b,cfg)
                finally:ad.aggregate=orig
                rec=dict(case=r,b=b,result=x,mode=m,cfg=e.opts,offline=None)
                sha=h.sig(truth7.semantic(rec))
                if part=='pilot':assert sha==ref
                logs=x['world']['search_log']
                js=[v['step'] for v in logs if v['f6'].get('result7',{}).get('steps')]
                assert len(js)==len(data),(m,len(js),len(data))
                h.log(W/tag/m/(r['id']+'.gz'),dict(doc=rec,capture=dict(zip(map(str,js),data)),sha=sha))
                print(j,m,r['id'],len(data),round(x['wall'],3),flush=True)
            tick(tag)
        meta=e.identity();assert not meta['denied']
        h.log(H/'scout'/(tag+'.json'),dict(start=tic,end=guard(),identity=meta,n=len(group),part=part))
if __name__=='__main__':
    if sys.argv[1]=='prepare':install()
    else:scout(*sys.argv[1:])
