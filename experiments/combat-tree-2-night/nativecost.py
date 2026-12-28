"""Single-worker natural outcomes. Retain the first record and all qualifying repeats."""
from clust2 import *
from hardpairs import paired
LABELS={'P':'P','r':'r','G':'G1','M':'W0','A':'D1','E':'E100','R':'Rotate','S':'E58'}
def status(a,v,version):
    if v.get('error')or not v.get('ok',True):return None
    if version=='panel':
        assert sum(v['bills'])==v['loss']
        return dict(win=int(not v['death']),paid=v['loss'],drink=v['drink'],discard=v['discard'],settled=v['settled'],
               ms=v['clock']['wall']/1e6,cpu=v['clock']['cpu']/1e6,steps=len(v['tape']),quotes=len(v.get('quotes',[])) or v.get('search',0))
    else:
        if a=='P':
            drink=v['drink'];drop=v['discard']
            steps=len(v['tape']);n=v['search']
        else:
            drink=sum(z['detail'].startswith('DrinkPotion')for z in v['steps'])
            drop=sum(z['detail'].startswith('DiscardPotion')for z in v['steps'])
            steps=len(v['steps']);n=len(v['calls'])
        return dict(win=int(v['won']),paid=v['paid'],drink=drink,discard=drop,settled=v['settled'],
                    ms=v['whole']/1e6,cpu=v['cpu']/1e6,steps=steps,quotes=n)
def extract(meta,orig,rep,version='panel'):
    dst=[]
    for name,v in orig.items():
        a=LABELS[name]if version=='panel'else name
        s=status(name,v,version)
        slow=status(name,rep[name],version) if rep else None
        both=bool(rep and s and slow)
        if both:
            assert all(s[k]==slow[k]for k in 'win paid drink discard settled steps quotes'.split())
            if version=='panel' or name=='P':assert v['tape']==rep[name]['tape']
            else:assert v['steps']==rep[name]['steps']
        vref=status('P',orig['P'],version)
        rref=status('P',rep['P'],version)if rep else None
        ratio=s['ms']/vref['ms']if s and vref else ''
        second=slow['ms']/rref['ms']if slow and rref else ''
        worst=max([x for x in [ratio,second]if x!=''],default='')
        cross=(max(s['ms'],slow['ms'])/min(vref['ms'],rref['ms']))if both and vref and rref and name!='P'else worst
        default=dict.fromkeys('win paid drink discard settled ms cpu steps quotes'.split(),'')
        dst.append(dict(meta,arm=a,ok=int(bool(s)),why=''if s else str(v.get('error','unknown'))[-220:],
              **(s or default),repeat=int(bool(rep)),repeat_ms=slow['ms']if slow else '',repeat_cpu=slow['cpu']if slow else '',
              repeat_problem=int(bool(rep and not slow and s)),ratio=ratio,second_ratio=second,
              maxratio=worst,crossratio=cross))
    return dst
def describe(rows,refs,title):
    group=defaultdict(list)
    for r in rows:group[r['room'],r['arm']].append(r)
    table(title+'-DETAIL.csv',rows)
    pairs=[];info=[]
    for (room,a),v in group.items():
        z=[x for x in v if x['ok']]
        if not z:continue
        both=[x for x in z if x['ratio']!='']
        ts=[x['ms']for x in z]
        rt=[x['maxratio']for x in both]
        slow=max(z,key=lambda x:x['ms'])
        summary=dict(room=room,arm=a,entered=len(v),complete=len(z),owners=len(set(x['donor']for x in z)),won=sum(x['win']for x in z),
             drinks=sum(x['drink']for x in z),ms=fmean(ts),cpu_ms=fmean(x['cpu']for x in z),
             median_ms=median(ts),p90_ms=pct(ts,.9),p95_ms=pct(ts,.95),max_ms=max(ts),slow=slow['key'],
             trials=len(ts)+sum(x['repeat_ms']!=''for x in z),incl_repeat_max_ms=max(ts+[x['repeat_ms']for x in z if x['repeat_ms']!='']),
             matchedP=len(both),p50_ratio=median(rt)if rt else '',p95_ratio=pct(rt,.95)if rt else '',
             max_ratio=max(rt,default=''),peak=both[rt.index(max(rt))]['key'] if rt else '',over20=sum(x>20 for x in rt),
             slowest_vs_fastest=max([x['crossratio']for x in both],default=''),cross_over20=sum(x['crossratio']>20 for x in both))
        info.append(summary)
        print(room,a,len(z),summary['won'],round(fmean(ts),1),round(max(rt,default=-1),2),summary['peak'],summary['over20'])
        for ref in refs:
            if ref==a:continue
            base={q['key']:q for q in group[room,ref]if q['ok']}
            usable=[(base[q['key']],q)for q in z if q['key']in base]
            data=[dict(donor=r['donor'],**{k+side:w[k]for side,w in [('_l',l),('_r',r)] for k in ('win','paid','drink','settled')}) for l,r in usable]
            pair=dict(room=room,left=ref,right=a,total_pairs=len(data),rescued=sum(r['win']>l['win']for l,r in usable),
                lost=sum(r['win']<l['win']for l,r in usable),both_dead=sum(not (r['win']or l['win'])for l,r in usable))
            pairs.extend(paired(pair,data))
    table(title+'-SUMMARY.csv',info)
    table(title+'-PAIRS.csv',pairs)
def panel(folder='oldmatch',title='PHYSICAL'):
    plan=get(folder+'/lock.json');records=[]
    for i,q in enumerate(plan['sample'][1:],1):
        x=get(f'{folder}/{i}.gz')
        assert x['key']==q['key']
        arm=plan['arms'];start=i%len(arm)
        assert x['order']==arm[start:]+arm[:start]
        records.extend(extract(dict(key=q['rank'],room=q['room'],donor=q['donor'],enemy=q['enemy'],order=x['order']),x['results'],x.get('repeat')))
    if folder=='park':
        print(len(records),max(z['maxratio']for z in records));return
    describe(records,['P','r','D1','E58'],title)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
