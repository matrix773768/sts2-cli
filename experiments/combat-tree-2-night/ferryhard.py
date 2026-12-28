"""Native paired comparison from lawful prefixes. Proof calls after P excluded from its wall."""
from human2 import *
from shelter import visible
from scene2 import turns
from life8 import Life
import gates8

def live(h,pr,u,tag,r,arm,cfg,entry=gate26):
    u.filter_step=visible
    hold=len(getattr(u,'holds',[]));count=getattr(u,'hits',0)
    start=stamp()
    v=encounter(h,pr,u,tag,r,arm,cfg,entry)
    watch=duration(start,stamp())
    v['sub_wall']=v['whole'];v['whole']=watch['wall']
    v['sub_cpu']=v.get('cpu',0);v['cpu']=watch['cpu']
    v['online_filter']=getattr(u,'hits',0)-count
    v['holds']=getattr(u,'holds',[])[hold:]
    return v

def shadow(keys='5_8',arms='Force,J100,J58,Focus,Power,Joint',dst='quick',tag='v34'):
    w=projector()
    source=get('winter/lock.json')
    family=fresh()
    with service(tag)as h,observe(tag)as u,closing(Life())as pr:
        for k in keys.split(','):
            r=family[k]
            for a in arms.split(','):
                name=f'{dst}/{k}-{a}.gz'
                if (OUT/name).exists():continue
                guard()
                v=live(h,pr,u,tag,r,a,Setup(**source['arms'][a]))
                save(name,v)
                assert v['ok'],v.get('error')
                print(k,a,v['paid'],round(v['whole']/1e6),v['online_filter'],len(v['holds']),sum(t[1]for t in v['holds']),flush=True)
def same(v,y):
    for f in 'ok won paid settled'.split():assert v[f]==y[f],f
    assert v['steps']==y['steps']
    for a,b in zip(v['calls'],y['calls'],strict=True):
        assert a['index']==b['index'] and a['offers']==b['offers']
        for name in 'state m j word length fee draw turn quote edges calls nodes'.split():assert a['d'][name]==b['d'][name]
def compare(dst='quick',title='SHELTER'):
    rows=[]
    for f in sorted((OUT/dst).glob('5_8-*.gz')):
        v=get(f);old=get('winter/'+f.name)
        same(v,old)
        row=dict(arm=v['arm'],key=v['key'],steps=len(v['steps']),paid=v['paid'],win=int(v['won']),
                 online=v['online_filter'],changes=len(v['holds']),examined=sum(t[1]for t in v['holds']),kept=sum(t[2]for t in v['holds']),
                 old_ms=old['whole']/1e6,new_ms=v['whole']/1e6,old_search=sum(c['wall'] for c in old['calls'])/1e6,new_search=sum(c['wall']for c in v['calls'])/1e6)
        rows.append(row)
        print(row['arm'],row['examined'],row['kept'],round(row['old_ms']),round(row['new_ms']))
    assert len(rows)==6
    table(title+'.csv',rows)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
