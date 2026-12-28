"""Cross-foot the stages without mixing policy versions or replacing locked records."""
from tnenv import *
from collections import Counter
import csv
def read(file):
    with (DOC/(file+'.csv')).open(encoding='utf8')as f:return list(csv.DictReader(f))
def key(row):return row.get('rank',row.get('key'))
def small():
    import extend
    authorized={r['rank']:r for r in extend.manifest()}
    assert len(authorized)==1416
    rows=[];used=set()
    def emit(k,name,ok,v,src,reason=''):
        assert k not in used
        r=authorized[k];used.add(k)
        assert r['phase']=='development' and r['issues']!=['withdrawn']
        if ok:assert r['room']==v['room']and k==key(v)
        rows.append(dict(rank=k,donor=r['donor'],room=r['room'],area=r['area'],batch=name,issues='|'.join(r['issues']),
                    source=src,completed=int(ok),line=v.get('arm','v19')if ok else'',
                    win=v.get('wins',v.get('won',v.get('win')))if ok else'',paid=v['paid']if ok else'',failure=reason))
    for v in read('EXT-CARDS'):
        if v['arm']!='D1':continue
        emit(key(v),'early',v['native']=='1',v,'EXT-CARDS',v['error'])
    for v in read('CAPSULES'):
        emit(key(v),'v19',v['v19']=='1',v,'CAPSULES',v['v19_error'])
    for title,label,reason in [('ACID-NATIVE','OrobicAcid','ACID.md'),('STOKE-FIGHTS','Stoke','STOKE-GATES.csv'),
            ('HN-NATIVE','HelloWorldCard','HN-OTHER.csv'),('DN-NATIVE','Distraction',''),('JN-NATIVE','Jackpot','JN-OTHER.csv')]:
        done={key(v):v for v in read(title)if v['arm']=='Tree'and v.get('tag','v60')=='v60'}
        parts={k for k,v in authorized.items()if v['issues']==[('potion.'if label=='OrobicAcid'else 'card.')+label]}
        assert done.keys()<=parts
        for k in sorted(parts,key=int):emit(k,label,k in done,done.get(k,{}),title,''if k in done else reason)
    assert len(rows)==467 and sum(r['completed']for r in rows)==379
    for room in ['Normal','Weak']:
        ys=[r for r in rows if r['room']==room];wins=[r for r in ys if r['completed']]
        print(room,len(ys),len(wins),len({r['donor']for r in wins}),sum(int(r['win'])for r in wins),Counter(r['batch']for r in wins))
    table('ADDED.csv',rows)
def hard():
    previous={(v['key'],v['arm']):v for v in read('GRANTS')+read('HX')+read('BIRD')}
    rows=[]
    def enter(group,k,arm,room,current,rec,calls,steps,src,new):
        assert k!='44_6'
        rows.append(dict(group=group,key=k,room=room,arm=arm,source=src,build=current,repaired=int(new),
             commands=int(steps),decisions=int(calls),wins=int(rec.get('win',rec.get('wins'))),paid=int(rec['paid'])))
    for v in read('ACROSS-TRACES'):
        a=v['arm'];k=v['key']
        if v['native']=='1':enter('across',k,a,v['room'],'v27',v,v['calls'],v['steps'],'ACROSS-TRACES',False)
        else:
            r=previous[k,a]
            t=r.get('version',r.get('tag','hx2'))
            enter('across',k,a,v['room'],t,r,r.get('decisions',r.get('quotes')),r['commands'],{'v36':'GRANTS','v37':'GRANTS','hx2':'HX','v62':'BIRD'}[t],True)
    for v in read('LATE'):
        if v['arm']in ['Tree','Leaf']:
            enter('north',v['key'],v['arm'],v['room'],v['before'],v,v['decisions'],v['commands'],'LATE',v['source']!='north')
    original={(v['key'],v['arm'])for v in read('SOUTH-ENTRY')if v['ok']=='1'}
    for v in read('SOUTH-PLUS'):
        if v['arm']in ['Tree','Leaf']:
            enter('south',v['key'],v['arm'],v['room'],v['build'],v,v['decisions'],int(v['commands'])+int(v['toolbox']),'SOUTH-PLUS',(v['key'],v['arm'])not in original)
    assert len(set((r['key'],r['arm'])for r in rows))==len(rows)==378
    for group in ['across','north','south']:
        for room in ['Elite','Boss']:
            for a in ['Tree','Leaf']:
                v=[r for r in rows if r['group']==group and r['room']==room and r['arm']==a]
                print(group,room,a,len(v),sum(x['wins']for x in v),sum(x['commands']for x in v),sum(x['repaired']for x in v))
    table('HARD-INVENTORY.csv',rows)
if __name__=='__main__':globals()[sys.argv[1]]()
