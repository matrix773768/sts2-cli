"""Read the committed-policy evidence backwards (ledger) and forwards (flow), independently of graph builder."""
from integral7 import levels
from score7 import *
def forward(q):
    info=q['info'];rows=q['graph']['GF'];n=len(rows);visits=0
    # Probability propagation by depth. Does not use the builder's order of dynamic programming.
    pending={1:F(1)};paid=F();lost=F();done=F();pot=F();height=0
    while pending:
        after=defaultdict(F)
        for i,mass in pending.items():
            if i==0:done+=mass;continue
            if i<0 or i>n:lost+=mass;continue
            u,check,w,l,c,d,*law=rows[i-1]
            visits+=1
            assert u==i and sum(law[1::2])==d and d>0
            paid+=mass*c;pot+=mass*sum(a in DRINK for a in path([0,w,l]))
            for k,a in zip(law[0::2],law[1::2]):
                after[k]+=mass*F(a,d)
        assert done+lost+sum(after.values())==1
        if after:height+=1
        pending=after
        if height>128:
            assert not info['old'];return None
    assert done+lost==1 and F(info['floor'])==paid and F(info['unresolved'])==lost
    if info['old']:assert not lost and paid==F(info['old']) and pot==F(info['drinks']) and info['height']==height
    return visits
def verify_alt(q,alt):
    nodes={row[1]:row for row in q['graph']['GF']};assert len(nodes)==len(q['graph']['GF'])
    bycode={v[0]:v[1]for v in nodes.values()};bycode[0]=0
    values={};cross=links=0;seen={}
    for j,actions,c,d,law,total,sq,drinks in alt['rows']:
        x=alt['ids'][j];tag=code(x)
        assert seen.setdefault(tag,x)==x and not won(x)
        bill=F(c);mass=defaultdict(F)
        for k,w in law:
            y=alt['ids'][k];terminal=won(y)
            key=0 if terminal else code(y)
            bill+=F(w,d)*(0 if terminal else values[k])
            mass[key]+=F(w,d)
        assert sum(mass.values())==1 and bill==F(total);values[j]=bill
        if tag not in nodes:
            assert not q['info']['old'];continue
        r=nodes[tag]
        assert path([0,r[2],r[3]])==actions and r[4]==c
        if all(k in bycode for k in r[6::2]):
            assert mass=={bycode[k]:F(w,r[5])for k,w in zip(r[6::2],r[7::2])}
            links+=1
        else:assert not q['info']['old']
        cross+=1
    if alt['info']['cost']:
        assert alt['info']['cost']==q['info']['old']==str(values[alt['index']])
        assert len(nodes)==cross==links
    return cross,links
def evidence():
    lock();plan=get('value/tasks.gz');cached={};out=[];coverage=Counter()
    for sig,x in plan['cases'].items():
        data=get(f'value/independent/{sig}.gz')
        band=0;proof=None
        for cap in levels():
            if (OUT/f'value/{cap}/{sig}.gz').is_file():
                proof=get(f'value/{cap}/{sig}.gz');band=cap
        assert proof
        info=proof['info']
        if info['reason']!='cycle':coverage['propagations']+=forward(proof)or 0
        n0,n1=verify_alt(proof,data)
        coverage['common_choices']+=n0;coverage['common_laws']+=n1
        coverage['decisions']+=info['n'];coverage['closed']+=bool(info['old'])
        coverage['random_laws']+=info['events'];coverage['roots']+=1
        cached[sig]=dict(cap=band,independent=data['info']['cost'],checks=n1,states=info['n'],
              resolved=info['old'],paid_floor=info['floor'],unpriced_mass=info['unresolved'],failure=info['reason'])
    for t in plan['calls']:
        u=cached[t['case']];p=u['resolved'];lower=F(t['lower']);v=F(t['new'])
        if p:assert F(p)>=lower
        gain=F(p)-v if p else None
        sharp=max(F(u['paid_floor']),lower)-v
        assert sharp>=F(t['guarantee'])>0 and (gain==None or gain>=sharp)
        out.append(dict(**t,**u,gain=''if gain==None else str(gain),minimum=str(sharp)))
    table('CONDITIONAL.csv',out);save('check/prices.json',coverage);print(coverage)
def integrate():
    z=lock();n=completed();records=tab('CONDITIONAL.csv');rows=[]
    cases={(int(x['ix']),x['name']):x for x in records};assert len(cases)==len(records)
    arms=['E-P','E-Q','E-D','E-W','J51-P','J51-Q','J51-D','J173-P','J173-Q','J173-D','K-Q','L-Q','S-P','S-Q','S-D']
    for a in arms:
        labels=[a]if not a.startswith('S-')else ['J51-'+a[-1],'J173-'+a[-1]]
        count=512 if labels[0]in EXTRA else n
        hit=[v for (ix,name),v in cases.items()if name in labels and ix<count]
        for col in ['guarantee','minimum','gain','paid']:
            if col=='gain'and any(not v[col]for v in hit):continue
            values=[F()for _ in range(128)]
            for row in hit:values[int(row['i'])]+=F(row[col])/(len(labels)*(count//128))
            y=interval(list(map(float,values)))
            row=dict(arm=a,kind=col,den=count*len(labels),observed=len(hit),closed=sum(bool(v['gain'])for v in hit),
               exact=str(sum(values)/128),**y)
            if col=='paid':
                q,=[q for q in tab('PAIR.csv')if q['group']=='all'and q['name']==a]
                assert abs(float(q['mean'])-y['mean'])<1e-12
            rows.append(row)
            if col=='gain':print(a,len(hit),y['mean'],y['low'],y['high'])
    # Difference of two estimates versus a common baseline. A new early switch
    # may preempt an old later one, so this is not a pointwise guarantee.
    for a in ('E','S','J51','J173'):
        families=[a]if a!='S'else ['J51','J173']
        hit=[x for x in records if x['name'].split('-')[0]in families and x['name'].split('-')[1]in ('P','D')]
        # Cancellation is legitimate only within the same condition and
        # frozen controller. Keep unresolved absolute costs open in the ledger.
        unmatched=Counter()
        vals=[F()for _ in range(128)]
        for x in hit:
            sign=1 if x['name'].endswith('-D')else -1
            if not x['gain']:
                unmatched[x['ix'],x['case'],x['new']]+=sign
                continue
            vals[int(x['i'])]+=F(x['gain'])*sign/(len(families)*(n//128))
        if any(unmatched.values()):continue
        rows.append(dict(arm=a+'-inc',kind='gain',den=n*len(families),observed=len(hit),closed=sum(bool(x['gain'])for x in hit),
                   exact=str(sum(vals)/128),**interval(list(map(float,vals)))))
    table('VALUE.csv',rows)
if __name__=='__main__':evidence();integrate()
