from hostactive import *
import numpy as np,blind
def heads():
    models=[(m['n'],m['seed'],[np.asarray(w,np.float32)for w in m['weights']])for m in cx.get('model/group.json')['models']if m['name']=='V4']
    assert [x[1]for x in models]==[3701,6419]
    d=cx.OUT/'bin/view2/tree9.exe'
    assert digest(d)==cx.get('freeze.json')['files']['bin/view2/tree9.exe']
    c=Counter();err=[0.,0.,0.];replay=[]
    with subprocess.Popen([d],stdin=-1,stdout=-1)as worker:
        for k in get('pilot.json')['keys']:
            data=get('pilot14/'+k+'.gz');compare(data['runs'])
            c['restored']+=1
            for oc in orders(data['runs']['joint4']['s']):
                records=oc['records']
                for _,j,t,(l,h),score,meta in oc['table']:
                    if h:continue
                    w,m,n,part,ok,prior,fit,predict,loss,pick,vector,x=meta
                    if not ok:
                        assert loss==0. and not vector
                        c['unavailable']+=1
                        continue
                    s=records[j][-1]
                    assert all(q['pub']['h']!=x['pub']['h'] for q in s)
                    answer=blind.run(worker,{'V4':models},[[s,[x]]],False)[0]['V4']
                    worker.stdin.write(blind.pack([[s,[x]]]));worker.stdin.flush()
                    rows=np.asarray(orjson.loads(worker.stdout.readline()),np.float32)
                    output=[]
                    for width,seed,weights in models:
                        a=rows.copy();a[:,width:]=0
                        output.append(blind.net(a,weights)*10.)
                    v=sum(output)/2
                    v[x['first'],1]=0
                    prices=[a[2]-x['base']+float(d)for a,d in zip(x['menu'],v[:,1],strict=True)]
                    assert pick==answer[1][0]==int(np.argmin(prices))
                    for i,z in enumerate((answer[0][0]-predict,loss+min(prices),max(abs(a-b)for a,b in zip(vector,prices)))):
                        err[i]=max(err[i],abs(z));assert abs(z)<0.0002,(i,z)
                    c['messages']+=1;c['actions']+=len(vector);c['single']+=int(len(vector)==1);c['flips']+=int(x['first']!=pick)
                    if len(replay)<2:replay.append([k,j,t,loss,pick])
        worker.stdin.close();assert worker.wait()==0
    info(c,err,save('parity.json',dict(counts=c,error=err,example=replay)))
def hidden(tag):
    with options('joint4',True),closing(Wide(tag))as host:
        for k in get('pilot.json')['keys'][:5]:
            w=get('pilot14/'+k+'.gz');r=w['r']
            y=runq(host,message(r),r,audit_salt=638119)
            a=w['runs']['joint4']['s'];b=y['s']
            assert project(a)==project(b)
            def stamp(s):
                return [[z.get(key)for key in ('snap','before','records','order','hit','after','table')]for z in orders(s)]
            assert stamp(a)==stamp(b)
            save('hidden/'+k+'.gz',orjson.dumps(y))
    info('hidden passed')
if __name__=='__main__':dict(heads=heads,hidden=hidden)[sys.argv[1]](*sys.argv[2:])
