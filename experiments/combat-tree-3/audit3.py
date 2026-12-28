"""No search, no action generation. Replay the submitted tapes independently."""
from repair3 import merged,check,stored,number8
from host3 import Host,coords,ticket
from env3 import *
import math
def dispatch(v,arm,tally):
    planned=[]
    for k,q in enumerate(v.get('decisions',[])):
        assert q['at']==len(planned)
        planned.extend(q['path'])
        if q.get('forced'):continue
        if q.get('complete'):
            assert q['done']==q['n']==len(q['mass'])==len(q['menu'])
            for j,values in enumerate(q['score']):
                win=values.index(max(values))
                assert all(math.isfinite(x)for x in values)
                assert win==q['ix'][j]==q['order'][j][0]
                tally['rankings']+=1
            use=1 if arm=='U'else 0
            assert q['chosen']==q['ix'][use] and q['path']==q['menu'][q['chosen']]['commit']
            for x,y in q['mass']:assert x>=0 and y>=0 and abs(x+y-1)<1.e-10
            tally['root_candidate_masses']+=q['n']
        if q.get('complete')is False:
            assert q['path']==q['backup']['path'] and 'score' not in q
            tally['fallback']+=1
        if 'F'in q or 'backup'in q:
            z=q.get('backup',q)
            assert z['ix']==z['head'][2] and z['path']==unpackword(z['head'][3],z['head'][4])
            assert z['F'][z['ix']][-1]==min(a[-1]for a in z['F'])
    if 'codes'in v:
        if v['death']:assert planned[:len(v['codes'])]==v['codes']
        else:assert planned==v['codes']
def replay(seq,v,c):
    assert len(seq)==len(v['tape'])+1 and 'settled'in seq[-1]
    assert seq[-1]['settled']==v['settled'] and (v['settled']<=0)==v['death']
    hp=seq[0]['board']['hp'];paid=0;heal=0;drink=0
    for j,a in enumerate(v['tape']):
        before=seq[j];after=seq[j+1]
        assert before['detail'][a]==v['moves'][j] and after['index']==a
        assert after['paid']==v['events'][j]
        drink+=before['detail'][a].startswith('DrinkPotion')
        for x,y in after['paid']:
            paid+=max(0,x-y)
            heal+=max(0,y-x)
            assert x>=0 and y>=0
    assert paid==v['loss']and drink==v['drink']
    c['moves']+=len(v['tape']);c['paid']+=paid;c['potions']+=drink;c['hp']+=v['settled']
    c['runs']+=1
    return (hp,paid,heal,drink,v['settled'])
def read3(groups,label):
    lock=check();t=base()
    # Zero ticket uses the unmodified G3. Others use a fresh, separately
    # compiled observer with no speculation, tap, branch requests or prices.
    g=t.b.Probe('g3');alt=Host('depth1')
    data=get('roster.gz')['data'];count=Counter();order=env5.hashlib.sha256()
    try:
        for group in groups.split(','):
            for i,r in enumerate(data[group]):
                f=get(stored(group,i));entry=coords(r)
                assert f['entry']==r['entry']
                for name in ('E','M','m'):
                    v=f[name]
                    assert v['path']==f['paths'][name]
                    assert [unpackword(u[2],u[3])for u in v['F'][:len(f['book'])]]==[a['path']for a in f['book']]
                    count['menus']+=1
                crc=digest(OUT/stored(group,i))
                for j in range(4):
                    if group=='review' and j==0 and not (OUT/f'high/{i}.gz').is_file():raise RuntimeError('missing refit')
                    row=merged(group,i,j)
                    assert row['fixed']==crc and row['entry']==r['entry']and row['key']==ticket(r,j)
                    assert set(row['results'])==set(row['order']) and len(row['order'])==len(row['results'])
                    arms={**row['results'],**row['suffix']}
                    cache={}
                    for a,v in arms.items():
                        if 'error'in v:
                            count['errors.'+a]+=1
                            continue
                        if a in f['paths']:
                            assert v['decisions'][0]['path']==f['paths'][a]
                            count['frozen']+=1
                        dispatch(v,a,count)
                        path=tuple(v['tape'])
                        if path not in cache:
                            if not j:
                                cache[path]=g(**entry,actions=list(path));count['g3']+=1
                            else:
                                cache[path]=alt(**entry,ticket=row['key'],actions=list(path));count['paired']+=1
                        e=replay(cache[path],v,count)
                        order.update(raw([group,i,j,a,path,e]))
                    for ab,source in row['alias'].items():
                        if not arms[source].get('error'):
                            assert arms[source]['decisions'][0]['path']==f['paths'][ab[0]]
                            count['alias']+=1
                    count['rows']+=1
                if i%16==15:print(group,i,count['runs'],count['moves'])
        print(dict(count))
        save(f'audit/{label}.json',dict(time=now(),order=order.hexdigest(),stats=count,config=digest(OUT/'lock.json')))
    finally:g.close();alt.close()
if __name__=='__main__':read3(*sys.argv[1:])
