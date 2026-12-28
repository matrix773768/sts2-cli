"""Read the native v35p tree protocol independently. Check every installed
edge, including representative fills and exact terminal/forced transitions."""
from env5 import *
from math import fsum
import struct
def check(body,static):
    rows=defaultdict(list)
    for b in body.splitlines():
        name,*a=b.split()
        rows[name.decode()].append(list(map(int,a)))
    acts=defaultdict(list);links=defaultdict(list);stats=Counter()
    for i,j,*z in rows['F']:
        assert len(acts[i])==j;acts[i].append(z)
    for i,j,*z in rows['O']:links[i,j].append(z)
    memo={};ids={q[0]:q[5]for q in rows['N']}
    for i,d,winner,state,mass,slot in reversed(rows['N']):
        values=[]
        for j,(path,n,c,draw,turn,end,b,kind,total)in enumerate(acts[i]):
            stats['moves']+=1;assert n>0
            if end:
                assert b==total==c*10**9 and kind==3
                stats['terminal']+=1
            children=links.get((i,j))
            if not children:
                assert b==total and kind!=1
                values.append(total)
                continue
            assert kind==1
            probs=[];amount=[]
            for l,code,pm,via,t,e,f,u,h,y,src,estimate,actual,cr,hv,sh,phase,bits in children:
                p=struct.unpack('d',struct.pack('Q',bits))[0]
                assert abs(p-pm/1e12)<1e-12 and 0<p<=1 and via>=0 and actual>=0
                if l>=0:
                    assert y==ids[l] and l>i and abs(memo[l]-actual)<2.
                    stats['link']+=1
                elif l==-1:
                    assert y==src and actual==0
                    stats['closed']+=1
                else:
                    assert l==-2 and y!=src and estimate==actual
                    stats['group']+=1
                probs.append(p);amount.append(p*(via+actual))
            assert abs(fsum(probs)-1.)<1e-8
            val=c*1e9+fsum(amount)
            assert abs(val-total)<3,(i,j,val,total)
            values.append(total);stats['averaged']+=1
        assert values[winner]-min(values)<=1
        memo[i]=values[winner];stats['nodes']+=1
    assert len(acts[0])==len(static['Q'])
    for row,f in zip(static['Q'],acts[0]):
        assert row[1:4]==f[:3] and (row[4],row[5])==(f[-3],f[-1])
    assert rows['N'][0][2]==static['T'][0][4]
    return stats
def run(tag):
    check_v2();pinned=get('lock.json');stats=Counter()
    exe=OUT/'math/net3/serve.exe'
    assert digest(exe)==pinned['integrity'][str(exe.relative_to(OUT))]
    env=dict(os.environ,MODELS_N5=os.pathsep.join(str(OUT/f'weights/{a}/model.bin')for a in ['a51','b51']))
    for role in ['transfer','review']:
        plan=get(role+'/selection.gz')
        for i in [0,1,3]:
            s=plan['normal'][i];old=get(f'{role}/static/{i}.gz')
            for model in 'EMB':
                m,budget=pinned['arms'][model]
                cmd=['vine',*s['code'],*s['state'],40,3+m*100,7,4,budget*1000,0,60000,38,0,0,*s['state']]
                v=subprocess.run([exe,G1],env=env,input=(' '.join(map(str,cmd))+'\n').encode(),stdout=-1,stderr=-1)
                if v.returncode:print(v.stderr[-460:]);v.check_returncode()
                stat=check(v.stdout,old['runs'][model])
                save(f'backup/{tag}/{role}-{i}-{model}.gz',v.stdout)
                stats.update(stat);stats['roots']+=1
    print(stats);save(f'backup/{tag}/result.json',stats)
if __name__=='__main__':run(sys.argv[1])
