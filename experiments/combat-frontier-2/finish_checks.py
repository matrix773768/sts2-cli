"""Final receipts. Read only frozen results, never launch a player."""
from native_env import *
def native():
    verify()
    groups=read(OUT/'intake.json')['groups']
    assert groups['test']==roster('test') and not list((OUT/'score').glob('*.gz'))
    assert set(r['i']for r in groups['dev']).isdisjoint(r['i']for r in groups['test'])
    result=[];per=[]
    for label in ['anchor/P','anchor/T','long/split','long/pooled','long/even','long/fixed','third/direct','third/more','fourth/direct','fourth/more']:
        rec=[]
        for j,r in enumerate(select(47)):
            src='dev/'+label+'-'+r['id']+'.gz'
            if not (OUT/src).exists():continue
            c=get(src);v=c['result']
            t=get('dev/anchor/T-'+r['id']+'.gz')['result']
            p=get('dev/anchor/P-'+r['id']+'.gz')['result']
            assert v['won']or not v['settled']
            rec.append(dict(arm=label,j=j,cell=r['cell'],won=int(v['won']),hp=v['settled'],delta=v['settled']-t['settled'],
                save=int(v['won'] and not t['won']),lost=int(t['won'] and not v['won']),drinks=v['drink'],
                changed=int(t['tape']!=v['tape']),time_ms=v['whole']/1e6,vsP=v['whole']/p['whole'],T=t['whole']/1e6))
        if not rec:continue
        per.extend(rec)
        row=dict(arm=label,n=len(rec),**{k:sum(x[k]for x in rec)for k in ('won','hp','delta','save','lost','drinks','changed','time_ms')},
                 vsT=sum(x['time_ms']for x in rec)/sum(x['T']for x in rec),maxP=max(x['vsP']for x in rec),worst=min(x['delta']for x in rec))
        result.append(row)
        print(label,*[round(y,3)for y in list(row.values())[1:]])
    save(D/'NATIVE-CHECK.csv',result);save(D/'NATIVE-DETAIL.csv',per)
def case():
    out=[]
    for f in W.glob('witness-*.json'):
        t=read(f);o=t['condition']
        for label in ('x','y'):
            u=t[label]
            assert F(u['now'])+F(u['future'])==F(u['total'])
            assert F(u['future'])==(1-F(u['zero']))*F(u['fail_mean']or 0)
            assert sum(F(p)for a,b,p in u['schedule'])==1
            out.append(dict(case=t['name'],i=o['i'],a=o['a'],h=o['hp'],hand=o['hand'],bag=o['bag'],reach=o['reach'],act=u['seq'],
                 now=u['now'],future=float(F(u['future'])),J=float(F(u['total'])),zero=float(F(u['zero'])),fail=float(F(u['fail_mean']))if u['fail_mean']else '',
                 kill_next=float(F(u['kill_by'][0])),exact_total=u['total']))
    save(D/'SINGLE-WITNESS.csv',out)
def extreme():
    from a1verify import op,unpack,tag
    out=[]
    with closing(op.Lab())as lab:
        for r in rows(D/'A1-CASES.csv'):
            if (r['arm'],r['other'])!=('D21','T'):continue
            z,i,a,s,n=map(int,(r[k]for k in ('z','i','a','master','n')))
            for m,k in [('T','T'),('D21','D')]:
                [q]=[x for ss,nn,x in unpack(tag(k,z,i,a))if s==ss and nn==n]
                if m=='D21':q=q[m]
                frames=lab(seed=n,init=True,actions=q['tape']);ctr=collections.Counter()
                g,paid,hist=op.replay(n,frames,ctr)
                assert ctr['win']==int(r[m+'_win']) and paid==int(r[m+'_loss']) and op.rid(g)==r['root']
                for j,(off,st,path,fee) in enumerate(hist):
                    board,h,b,e,shield=st
                    out.append(dict(case=r['extreme'],arm=m,segment=j,state='.'.join(map(str,board)),hand=op.hand(h),bag=op.hand(b),energy=e,block=shield,chosen='.'.join(path),fee=fee))
    save(D/'A1-REPLAY.csv',out)
if __name__=='__main__':
    native();case();extreme()
