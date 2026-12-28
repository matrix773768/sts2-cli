"""Pair combat outcomes on immutable schedules. Do not pool the three rule domains."""
from n5_stats5 import *
def mathgames():
    rows=[];missing=[]
    for split in SPLITS:
        s=get(split+'/selection.gz')
        for i,r in enumerate(s['normal']+s['weak']):
            for j in range(s['control']['tickets']):
                v=get(f'{split}/plays/{i}-{j}.gz')
                assert v['ticket']==number('external-math5',r['entry'],j)
                assert set(v['runs'])==set('EMBmbG'+('Ll' if i<s['control']['same'] else ''))
                for arm,q in v['runs'].items():
                    y,ok,end,policy=q['B'][0];t=q.get('T',[])
                    assert sum(a[3]for a in t)==y
                    info=dict(split=split,world=r['seed'],entry=i,cond=j,room=r['room'],enc=r['enc'],act=0,
                        source='tree',arm=arm,success=ok,ms=q['wall']/1e6,policy=policy/1e6,loss=y,death=0,drug=None,
                        menus=sum(x[14]for x in t),steps=len(t),opened=sum(x[15]for x in t),
                        generated=sum(x[10]for x in t),calls=sum(x[11]for x in t),fuel=sum(x[7]for x in t)/1e6,
                        pricing=sum(x[12]for x in t)/1e6,generating=sum(x[13]for x in t)/1e6,
                        stops=sum(x[9]==1 for x in t),other=sum(x[9]>1 for x in t),
                        first=str(t[0][1:3]) if t else None)
                    rows.append(info)
                    if not ok:missing.append(info)
    return rows,missing
def realgames():
    rows=[];missing=[]
    for split in SPLITS:
        s=get(split+'/selection.gz')
        for i,r in enumerate(s['real']):
            rec=get(f'{split}/real/{i}.gz')
            if 'error'not in rec:
                assert rec['q']['ids']==[0,number('external5',r['world'],r['off'],1)]
            for j in range(2):
                for arm in 'NMBHmbh':
                    info=dict(source='live',split=split,world=r['world'],entry=i,cond=j,room=r['room'],enc=r['enc'],act=r['act'],arm=arm)
                    a=rec if 'error'in rec else rec['runs'][j][arm]
                    if 'error'in a:
                        info.update(success=0,error=str(a['error'])[:250])
                        missing.append(info)
                    else:
                        assert a['death']==(a['hp']<=0)
                        info.update(ms=a['wall']/1e6,success=1,death=int(a['death']),loss=a['loss'],drug=a['pots'],
                                calls=a['quotes'],menus=a['menus'],unavailable=len(a['miss']),steps=len(a['steps']),
                                generating=a['parts'][0]/1e6,pricing=a['parts'][1]/1e6,executing=a['parts'][2]/1e6,
                                first=str(a['steps'][0][0]))
                    rows.append(info)
    return rows,missing
def panels():
    rows=[];missing=[]
    for i,r in enumerate(get('lock.json')['full_dev']['keys'],1):
        rec=get('field/'+str(i)+'.gz')
        assert rec['key']==r['key']
        for trial in ['results','repeat']:
            if trial not in rec:continue
            for arm,v in rec[trial].items():
                info=dict(split='DEV',world=r['donor'],entry=i,rank=r['rank'],cond=trial,arm=arm,act=1,source='DEV',room=r['room'],enc=r['enemy'])
                if 'error'in v:
                    info.update(success=0,error=str(v['error'])[:200]);missing.append(info)
                else:
                    assert v['loss']==sum(v['bills'])
                    info.update(success=1,loss=v['loss'],death=int(v['death']),drug=v['drink'],ms=v['clock']['wall']/1e6,
                        p=rec[trial]['P']['clock']['wall']/1e6,ratio=v['clock']['wall']/rec[trial]['P']['clock']['wall'],first=str(v['tape'][0]))
                rows.append(info)
    return rows,missing
def build():
    allrows=[];errors=[]
    for fn in [mathgames,realgames,panels]:
        rows,fail=fn();allrows+=rows;errors+=fail
    save('matches.gz',allrows);return allrows
def split(rows,source):
    for split,z in (splitlist(rows)if source!='DEV'else [('DEV',rows)]):
        for (act,),a in groups(z,'act').items():
            views=['all','Normal','Elite','Boss','Weak'] if source=='live' else ['Normal','Weak']
            if source=='live'and split!='both':views=['all']
            if source=='DEV':views+=['all']
            for room in views:
                r=[x for x in a if room=='all'or x['room']==room]
                if r:yield dict(source=source,split=split,act=act,room=room),r
def comb(source):
    if source=='tree':
        return [('E','M'),('E','m'),('EE','Mm'),('B','M'),('b','m'),('Bb','Mm'),('G','E'),('GG','Mm'),
            ('E','B'),('E','b'),('E','L'),('E','l'),('EE','Ll'),('Mm','Ll')]
    if source=='live':
        return [('N','M'),('N','m'),('NN','Mm'),('B','M'),('b','m'),('Bb','Mm'),('N','H'),('N','h'),('NN','Hh'),
            ('H','M'),('h','m'),('Hh','Mm'),('NN','Bb')]
    return [('r','E'),('r','G'),('r','M'),('P','M'),('E','M'),('B','M'),('G','M')]
def compare(data,left,right):
    rows=[]
    for (w,e,c),g in groups(data,'world','entry','cond').items():
        a={r['arm']:r for r in g}
        assert len(g)==len(a)
        if any(k not in a for k in left+right):continue
        for u,v in zip(left,right,strict=True):
            x=a[u];y=a[v]
            item=dict(world=w,entry=e,cond=c,x=u,y=v,ok=x['success']*y['success'],enc=x['enc'],split=x['split'])
            if item['ok']:
                d,e0=x['death'],y['death'];good=(d+e0==0)
                item.update(common=int(good),both=int(d+e0==2),back=int(d>e0),reverse=int(d<e0),win=d-e0,
                    gain=x['loss']-y['loss'] if good else None,fee=x['loss'] if good else None,repl=y['loss'] if good else None,
                    drug=x['drug']-y['drug']if good and x['drug'] is not None else None,
                    d0=x['ms'],d1=y['ms'],changed=int(x['first']!=y['first']))
            rows.append(item)
    return rows
def report(data):
    costs=[];out=[];bad=[];extremes=[];live=[]
    for (source,),rows in groups(data,'source').items():
        for tag,g in split(rows,source):
            for (a,),z in groups(g,'arm').items():
                active=[r for r in z if r['success']]
                cost=dict(tag,arm=a,planned=len(z),ok=len(active),dead=sum(r['death']for r in active))
                if active:
                    cost.update(times([r['ms']for r in active]),**{k:means([r[k]for r in active]) for k in
                        ('policy','calls','menus','steps','opened','fuel','generated','pricing','generating','executing','stops','other','unavailable')if k in active[0]})
                    if source=='DEV':
                        extreme=max(active,key=lambda r:r['ratio'])
                        cost.update(maxP=fmt(extreme['ratio']),worstP=extreme['rank'],trial=extreme['cond'])
                costs.append(cost)
                if source=='live' and tag['split']=='both'and tag['room']=='all':
                    counted=Counter()
                    for x in active:
                        v=get(f"{x['split']}/real/{x['entry']}.gz")['runs'][x['cond']][a]
                        counted.update(v['miss'])
                    live.append(dict(act=tag['act'],arm=a,**counted))
            if source=='DEV':g=[x for x in g if x['cond']=='results']
            for left,right in comb(source):
                t=compare(g,left,right)
                if not t:continue
                base=dict(tag,old=left,new=right)
                ok=[r for r in t if r['ok']]
                line=dict(base,planned=len(t),usable=len(ok),worlds=len(set(r['world']for r in ok)))
                if ok:
                    line.update({k:sum(x[k]for x in ok)for k in ('common','back','reverse','both','changed')})
                    line.update(ratio=fmt(sum(x['d1']for x in ok)/sum(x['d0']for x in ok)),**stat(ok,'fee','repl','drug'))
                    line.update(ci(ok))
                    if source!='tree':line.update(ci(ok,'win','w_'))
                    q=[v for v in ok if v.get('common')]
                    if q:
                        line.update(worst=min(a['gain']for a in q),best=max(a['gain']for a in q))
                    if tag['split']=='both' and right=='Mm' and left in ('NN','EE') and tag['room']in ('Normal','all'):
                        for p in ok:
                            if p['win']or p['gain']in (line.get('worst'),line.get('best')):
                                extremes.append(dict(base,**p))
                out.append(line)
    for r in data:
        if not r['success']:bad.append(r)
    table('TIMING.csv',costs);table('MATCH.csv',out)
    table('EXTREMES.csv',extremes);table('HANDOFF.csv',live)
    if bad:table('EXCLUDED.csv',bad)
    table('FIELD.csv',[r for r in data if r['source']=='DEV'])
    for line in out:
        if line['room']in ('all','Normal','Weak') and line['split']in ('both','DEV')and line['new']in ('Mm','M')and line['old'] in ('EE','NN','r','Bb') and (line['source']!='live'or line['room']=='all'):
            print(*(line.get(k)for k in 'source act room old new planned usable back reverse fee repl mean lo hi ratio'.split()))
if __name__=='__main__':report(build())
