from base10 import *
def run():
    logs=[]
    for p,args in [(HERE.parent/'panel-access-1/access.py',[]),(HERE.parent/'panel-access-1/test_access.py',['-v']),
                   (OUT/'kit/check_history.py',[ROOT]),(OUT/'kit/feedback_smoke.py',[])]:
        r=subprocess.run([sys.executable,'-B','-X','utf8',p,*args],check=True,capture_output=True)
        logs.extend([r.stdout,r.stderr])
    store('preflight.txt',b''.join(logs))
    authorized()
    prior=inputs()
    known={v['rank']:v for v in prior}
    closed=[t['rank']for t in csvread(D9/'SMALL.csv')if t['status']=='exact']
    assert len(set(closed))==41
    opened={t['rank']for t in csvread(c.LAB/'MATCHED.csv')if t['free_status']=='open'}
    other=sorted([k for k,v in known.items()if v['room']=='Normal' and k in opened],
                 key=lambda k:sha(raw(['probe10',k])))
    panel=closed+other[:22]
    assert not set(panel)&{'5786','24978','24986'}
    store('admission/plan.json',dict(closed=closed,open=other[:22]))
    for r,g,u in verify_all(set(panel)):
        t=known[r['rank']]
        assert list(g.code)==t['code'] and list(map(str,g.init))==t['state']
        assert not g.init[124]
        store('admission/'+r['rank']+'.json',dict(meta=info([r])[0],code=list(g.code),state=list(g.init),j=t['j']))
    print('authorized',len(authorized()),'current roots',len(panel),'excluded',len(owners()))
if __name__=='__main__':run()
