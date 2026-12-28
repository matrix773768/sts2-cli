"""Report all outcomes and paired survivor costs separately."""
from dock2 import *
from clust2 import boot,pct
from statistics import median
def paired(head,records):
    out=[]
    for metric in ['win','drink','joint_paid','joint_settled']:
        one,two=(('paid','paid')if metric=='joint_paid'else('settled','settled')if metric=='joint_settled'else(metric,metric))
        donor=defaultdict(list)
        for r in records:
            if metric.startswith('joint')and not r['win_l']*r['win_r']:continue
            donor[r['donor']].append((r[one+'_l'],r[two+'_r']))
        if not donor:continue
        l={k:fmean(u[0]for u in v)for k,v in donor.items()}
        r={k:fmean(u[1]for u in v)for k,v in donor.items()}
        sign=1 if metric in ('joint_paid','drink')else -1
        out.append(dict(head,metric=metric,pairs=sum(map(len,donor.values())),a=fmean(l.values()),b=fmean(r.values()),
                    **boot({k:sign*(l[k]-r[k])for k in l})))
    return out
def across(folder='across',label='ACROSS',left='Leaf',right='Tree'):
    f=fresh();rows=[];summary=[]
    for room in ['Elite','Boss']:
        z=[]
        for k,r in f.items():
            if r['prefix']['room']!=room:continue
            row=dict(key=k,donor=r['donor'],room=room,enc=r['prefix']['enc'])
            for l,a in [('l',left),('r',right)]:
                v=get(f'{folder}/{k}-{a}.gz')
                if not v['ok']:break
                row.update({name+'_'+l:q for name,q in dict(win=int(v['won']),paid=v['paid'],settled=v['settled'],
                    drink=sum(t['detail'].startswith('DrinkPotion')for t in v['steps']),
                    ms=v['whole']/1e6,cpu=v['cpu']/1e6,search=sum(c['wall']for c in v['calls'])/1e6).items()})
            else:z.append(row)
        rows.extend(z)
        for side in ['l','r']:
            t=[r['ms_'+side]for r in z]
            print(room,side,len(t),sum(r['win_'+side]for r in z),sum(r['drink_'+side]for r in z),
                fmean(t),median(t),pct(t,.95),max(t),z[t.index(max(t))]['key'],fmean(r['cpu_'+side]for r in z))
        print('saved',[r['key']for r in z if r['win_l']<r['win_r']],'lost',[r['key']for r in z if r['win_l']>r['win_r']],
            'deaths',[r['key']for r in z if not r['win_r']])
        pairs=paired(dict(room=room,left=left,right=right),z)
        for t in pairs:print(t['metric'],*[round(t[q],3)for q in ['pairs','donors','a','b','gain','drop','ci025','ci975']])
        summary.extend(pairs)
    table(label+'-DETAIL.csv',rows);table(label+'-PAIRS.csv',summary)
if __name__=='__main__':across(*sys.argv[1:])
