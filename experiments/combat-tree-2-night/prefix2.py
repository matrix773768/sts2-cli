"""Same salts and common receding continuations for decisions committed before reveal."""
from transfer2 import *
from reticket import review
from clust2 import boot
ALTS=['D1','E58','E100','Rotate']
AUX='v32'
def menu(r):
    x=r['rank']
    first=get(f'transfer/solo/{x}-0.gz')
    assert first['key']==r['key']
    words={a:tuple(first['runs'][a]['steps'][0][3:5])for a in ALTS}
    distinct=list(dict.fromkeys(words.values()))
    return [list(v.to_bytes(n,'little'))for v,n in distinct],{k:distinct.index(v)for k,v in words.items()}
def collect2(workers='5',dst='reeval'):
    c=limb(58);spec=get('transfer.json')
    assert spec==specification()
    keep(dst+'/lock.json',dict(tag=AUX,binary=pin(executable(AUX)),rows=pin(OUT/'transfer.json'),
           first=pin(OUT/'transfer/solo/lock.json'),arms=ALTS,tail=asdict(c),program=pin(HOME/'prefix2.py')))
    todo=iter(roots())
    def work(index):
        with service(AUX)as h:
            for r in todo:
                x=r['rank'];f=f'{dst}/{x}.gz'
                if (OUT/f).exists():continue
                guard()
                a,m=menu(r)
                salts=[number(SALT,r['key'],j)for j in range(K)]
                if len(a)>1:
                    b=review(h,r,r['state'],a,c,salts,7)
                    bad=sorted({i for i,_,_,p,*_ in b['Y']if p<0})
                    probe=[q for q in b['Y']if q[:3]==[0,m['E58'],1]]
                    first=get(f'transfer/solo/{x}-0.gz')['runs']['E58']
                    assert probe[0][3:]==[first['paid'],len(first['steps']),first['last']],(x,probe)
                    print(x,len(a),b['Y2'][0],len(bad),flush=True)
                else:b=None;bad=[]
                save(f,dict(acts=a,ix=m,salts=salts,fail=bad,trace=b))
    with ThreadPoolExecutor(int(workers))as pool:list(pool.map(work,range(int(workers))))
def specification():return spec()
def common(dst='reeval',label='SWAP'):
    data=[];summary=[];audit=0;entries=0;lost=0
    for r in roots():
        x=r['rank']
        v=get(dst+'/'+x+'.gz')
        a,m=menu(r)
        assert (a,m)==(v['acts'],v['ix'])
        phase=range(K)
        filled={i for i in phase if i not in v['fail']}
        assert filled
        multi=len(a)>1
        ys={(i,j,t):(p,n,h)for i,j,t,p,n,h in v['trace']['Y']}if multi else {}
        entries+=int(multi);lost+=len(v['fail'])
        changes=defaultdict(list)
        for i in phase:
            src='batch'if i else 'solo'
            q=get(f'transfer/{src}/{x}-{i}.gz')
            assert q['salt']==v['salts'][i]==number(SALT,r['key'],i)
            z=q['runs']
            for name in ALTS:
                w,n=z[name]['steps'][0][3:5]
                assert list(w.to_bytes(n,'little'))==a[m[name]]
            if i not in filled:continue
            if multi:
                s=z['E58']
                assert ys[i,m['E58'],1]==(s['paid'],len(s['steps']),s['last'])
                audit+=1
            for left,right in [('D1','E58'),('D1','E100'),('D1','Rotate'),('Rotate','E58'),('E58','E100')]:
                fixed=[ys[i,m[left],t][0]-ys[i,m[right],t][0]if multi else 0 for t in (0,1)]
                live=z[left]['paid']-z[right]['paid']
                changes[left,right].append([*fixed,live,live-fixed[1]])
        for (l,g),values in changes.items():
            data.append(dict(room=r['room'],rank=x,donor=r['donor'],left=l,right=g,n=len(values),changed=int(m[l]!=m[g]),
                         code_a=' '.join(map(str,a[m[l]])),code_b=' '.join(map(str,a[m[g]])),
                         **dict(zip(('G1','E58','own','residual'),map(fmean,zip(*values))))))
    for room in ('Normal','Weak'):
        for l,g in changes:
            group=[t for t in data if t['room']==room and t['left']==l and t['right']==g]
            for role in ('all','changed','same'):
                z=[t for t in group if role=='all'or t['changed']==int(role=='changed')]
                if not z:continue
                for metric in ('G1','E58','own','residual'):
                    row=dict(room=room,left=l,right=g,role=role,metric=metric,pairs=sum(t['n']for t in z),
                             **boot({t['donor']:t[metric]for t in z}))
                    summary.append(row)
                    if room=='Normal' and l=='D1'and role=='all':
                        print(g,metric,*[round(row[k],4)for k in ('gain','ci025','ci975','drop','worst_gain')])
    print(entries,'repriced',audit,'identity matches',lost,'incomplete')
    table(label+'.csv',summary);table(label+'-PAIRS.csv',data)
    save(dst+'/identity.json',dict(n=entries,tests=audit,failed=lost))
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
