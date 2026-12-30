"""Independent b7 returns on published slots. Same sequences have identically zero delta."""
from tablecx import *
def u(h):return h+48 if h else 0
def verify(a):
    key=a['r']['key']
    z={slot:[]for slot in a['ids']}
    if not z:return z
    for j in range(0,16,4):
        x=get(f'judge/{key}-{j:02}.gz')
        assert x['menu']==a['menu'] and x['ids']==a['ids'] and x['start']==a['start']+(j<<12) and not x['roll']
        assert len(x['runs'])==4
        for row in x['runs']:
            for slot,v in zip(x['ids'],row,strict=True):
                assert v[0]is not None and v[2]>0 and v[3]>0 and v[4]<4096
                z[slot].append(v)
    return z
def main():
    a=get('choices.json')
    rawrows=[];table=[]
    for item in a['items']:
        r=item['r'];key=r['key'];menu=item['menu']
        data=verify(item)
        for slot,rows in data.items():
            h=[u(v[0])for v in rows]
            table.append(dict(key=key,slot=slot,fragment='.'.join(map(str,menu[slot])),start=item['start'],n=len(h),
               win=sum(int(v[0]>0)for v in rows),avg=mean(h),se=statistics.stdev(h)/4,
               paid=mean(v[1]for v in rows),potion=mean(v[5]for v in rows)))
        for name,v in item['groups'].items():
            pairs=[(m,'same')for m in v if m!='same']+[('V4',k)for k in ('fit','more','rank0')if k in v]
            if name=='sparse':pairs+=[('net2','fit4')]
            for m,ref in pairs:
                j=v[m];l=v[ref]
                du=[];survive=[];pot=[];dc=[];won=lost=0
                if j!=l:
                    for p,q in zip(data[j],data[l],strict=True):
                        du.append(u(p[0])-u(q[0]))
                        dc.append(p[1]+128*(not p[0])-q[1]-128*(not q[0]))
                        won+=int(bool(p[0])and not q[0]);lost+=int(bool(q[0])and not p[0])
                        pot.append(p[5]-q[5])
                        if p[0]and q[0]:survive.append(p[1]-q[1])
                rawrows.append(dict(key=key,donor=r['donor'],cell=r['cell'],stage=name,m=m,ref=ref,chosen=j,opponent=l,
                    changed=int(j!=l),n=len(du),du=mean(du)if du else 0.,se=statistics.stdev(du)/4 if du else 0.,
                    dc=mean(dc)if dc else 0.,dp=mean(pot)if pot else 0.,rescued=won,lost=lost,co=len(survive),
                    paid=sum(survive),nonidentical=sum(u!=0 for u in du)))
    totals=[]
    for (name,m,ref),t in sorted(groupby(rawrows,lambda r:(r['stage'],r['m'],r['ref'])).items()):
        change=[q for q in t if q['changed']]
        co=sum(q['co']for q in change)
        totals.append(dict(stage=name,m=m,ref=ref,**paired(t,'du'),changed=len(change),
            changed_du=avg(change,'du')if change else '',improve=sum(q['du']>0 for q in t),
            worse=sum(q['du']<0 for q in t),tied=sum(q['du']==0 for q in change),
            **{k:sum(q[k]for q in t)for k in ['rescued','lost','co']},
            shared_paid=sum(q['paid']for q in t)/co if co else '',**stats(t,'dc dp')))
    report('SLOTS',table);report('BOOK',rawrows);report('PAIRS',totals)
    info('n',len(table)*16)
    for z in totals:
        if z['ref']=='same'or z['m']=='net2':info(z['stage'],z['m'],z['ref'],z['changed'],round(z['avg'],4),round(z['low'],4),round(z['high'],4))
if __name__=='__main__':main()
