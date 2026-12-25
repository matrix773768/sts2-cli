from sample1 import *
import host
def brief(w,z,s):
    assert w['world']==s and len(w['tape'])==w['steps']
    assert w['audit_root_public']['board']['hp']==64
    assert w['por']['counts'][0]==0
    assert all(v['stats']['steps']<=w['por']['cap']for v in w['search_log'])
    return dict(seed=s,steps=w['steps'],status=w['status'],enc=IDS[s%8],tape=w['tape'],cap=w['por']['cap'],**z)
def run(folder,items):
    lab=Lab();host.boot(folder)
    put(folder/'cfg.json',[host.bb.config('P'),host.bb.config('RC')])
    host.play(0,'P');host.play(0,'W')
    log=[]
    for j,(s,*_)in enumerate(items):
        for a in (['P','W']if j%2==0 else ['W','P']):
            dst=folder/'raw'/f'{s}-{a}.gz'
            if dst.exists():
                obj=read(dst);w=obj['w'];z=obj['timing']
            else:
                w,z=host.play(s,a);put(dst,dict(w=w,timing=z))
            b=brief(w,z,s)
            f=lab(seed=s,init=True,actions=w['tape'])
            assert w['audit_root_public']['board']==f[0]['board']
            c=Counter();loss,seq=replay(f,c)
            if c['win']:assert w['settled'][0]['hp']==f[-1]['settled'] and w['status']=='BattleVictory'
            else:print('incomplete',s,a,b['status'])
            log.append(dict(arm=a,loss=loss,history=seq,c=c,digest=hashfile(dst),**b))
        if j%25==0:print(j,now(),round(sum(a['wall']for a in log),2),flush=True)
    put(folder/'run.gz',log);lab.close()
    print(len(log),Counter(x['status']for x in log),now(),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='pilot':run(K/'pilot'/sys.argv[2],[(s,) for s in range(8,24)])
    else:run(K/'results'/sys.argv[1],read(K/'design/paired.json'))
