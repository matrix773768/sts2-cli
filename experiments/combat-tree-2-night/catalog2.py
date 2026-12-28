"""Trace-level receipts. Development after freezing the independent transfer."""
from tnenv import *
def dual():
    rows=[];control=[]
    for k in ('31_5','21_7'):
        a=k=='31_5'
        for arm in ('Leaf','Tree','Power','Long'):
            f=f'tf1/v36-{k}-{arm}.gz' if a else f'lease/{k}-{arm}.gz'
            v=get(f);assert v['ok']
            played=[];hold=[]
            for i,t in enumerate(v['steps']):
                assert t['a']in t['choices'] and 0<t['num']<=t['den']
                assert t['paid']==sum(max(0,x-y)for x,y in t['frame']['paid'])
                if (a and t['den']==33)or (not a and t['s'][27]==18):played.append(str(t['turn']))
                s=t['s']
                if (s[139] or (a and s[385]))and s[27]!=18:
                    hold.append((s[139],s[385] if a else 0))
            assert v['paid']==sum(t['paid']for t in v['steps'])
            rows.append(dict(version='v36'if a else 'v37',key=k,arm=arm,ok=1,win=int(v['won']),paid=v['paid'],
                quotes=len(v['calls']),commands=len(v['steps']),wall_ms=v['whole']/1e6,
                revelation_turns=' '.join(played),grants=' '.join(f'{b}+{c}'for b,c in dict.fromkeys(hold)),
                skipped=sum(t['a']==101 for t in v['steps']),free_hits=sum(t['a']in (88,93)for t in v['steps'])))
    for i in range(132):
        v=get(f'ctrl36/{i}.gz');assert v['ok']
        for j,t in enumerate(v['steps']):
            assert t['a']in t['choices'] and 0<t['num']<=t['den']
            assert t['paid']==sum(max(0,x-y)for x,y in t['frame']['paid'])
            if j<2:assert t['num']==1 and t['den']==33
        q=v['steps'][2];a,b=v['targets']
        control.append(dict(i=i,commands=len(v['steps']),offered1=a,offered2=b,duplicate=int(a==b),
              both=int(q['s'][386]>0),second_first=int(q['a']==93),used=sum(t['a']in(88,93)for t in v['steps'])))
    print({k:sum(r[k]for r in control)for k in ['commands','duplicate','both','second_first','used']})
    table('GRANTS.csv',rows);table('TWO-BLADES.csv',control)
if __name__=='__main__':dual()
