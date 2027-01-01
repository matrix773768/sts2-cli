"""One-step update on a shared KB. External simulations here are matched Plan continuations."""
from demo11 import *
from correct11 import *
def collect(m,g):
    p=W/'native/N'/g
    out=[]
    for f in sorted(p.glob('*.gz')):
        x=read(f);a=x['rows'][0]
        if not a['cuts']:continue
        bs=[r['c']for r in a['cuts']]
        mu,_,z,_,fs,*_=online(m,*pack(bs))
        for i,b in enumerate(bs):
            price=float(mu[i,0])*80
            obs=forecast(b)
            features=columns(b['hp'],price,float(z[i,4])*25,float(fs[i,0,0]),obs)
            out.append([x['id'],i,price,a['end'],features,obs])
    return out
@torch.inference_mode()
def prepare():
    t=time.monotonic();m=load(model('KB'))
    a,b=(collect(m,g)for g in ('train','dev'))
    store(W/'evidence/fit.gz',dict(train=a,dev=b))
    out={}
    for mode,ncol in [('metadata',3),('planning',7)]:
        x=np.array([x[4][:ncol] for x in a if x[4]])
        y=np.array([x[3]-x[2]for x in a if x[4]])
        weights=np.linalg.solve(x.T@x+np.eye(ncol)*20,x.T@y).tolist()
        new=[revise(mu,fe,weights)for _,i,mu,y,fe,_ in b]
        out[mode]=dict(weight=weights,n=len(a),d=len(b),valid=sum(r[4]!=None for r in b),mae=st.mean(abs(v-r[3])for v,r in zip(new,b)))
    out['base']=st.mean(abs(r[2]-r[3])for r in b)
    out['seconds']=time.monotonic()-t
    log(H/'evidence.json',out);print(out,flush=True)
def load_e():
    engines['PlanE']=Correct(engines['KB'].m,read(H/'evidence.json')['planning']['weight'])
def swaps():
    sample=cases('pilot')
    preload(['KB']);load_e()
    # Use a different, complete offline module and a stripped copy for each variant.
    from fit11 import Witness
    w=Witness(engines['KB'].m.w)
    w.load_state_dict(torch.load(H/'models/main_KB_110.offline',weights_only=True))
    offline=dict(value=engines['KB'].m,witness=w)
    w.register_forward_hook(lambda *a:(_ for _ in ()).throw(RuntimeError('online W')))
    stripped=load(model('KB'));audit=[];reports=[]
    with closing(connect())as host:
        import adapt11
        for idx,(r,b)in enumerate(sample[::2]):
            for rot in range(2):
                for k,variant in enumerate(('disabled','randomized','stripped')):
                    if k==1:
                        for p in w.parameters():p.data.normal_()
                    engines['KB']=Quotes(offline['value'] if k<2 else stripped)
                    start('KB')
                    tape=[]
                    engines['KB'].audit=tape
                    x=host.run(b,config('KB'),dict(audit_force=[],resalt_at=0,resalt_key=19010000300+rot+idx*19))
                    first=x['world']['search_log'][0]
                    if not details or details[0]['step']!=0 or not details[0]['stages']:continue
                    root=details[0];cols=[v for d,bs,arr in tape[:1]for v in arr]
                    if not cols:continue
                    inp=tape[0][1]
                    audit.append(dict(case=r['id'],swap=str(rot),variant=variant,input_hash=sig([x['world']['audit_root_public'],inp]),
                        questions_hash=sig([questions(v)for v in inp]),trial_stream='F7 domain 0 and locked followups',
                        commit_hash=sig([first['f6']['commit'],root['stages']]),quotes=cols,w_calls=0,hidden_read=False,label_read=False,has_w_weights=k!=2))
                    reports.append([r['id'],rot,k,sig(x['world']['tape']),x['world']['settled'][0]['hp']])
            print(r['id'],len(audit),flush=True)
        assert not host.identity()['denied']
    put(W/'evidence/audit.jsonl',b''.join(orjson.dumps(row)+b'\n'for row in audit))
    store(W/'evidence/real.gz',reports)
if __name__=='__main__':
    if sys.argv[1]=='prepare':prepare()
    else:swaps()
