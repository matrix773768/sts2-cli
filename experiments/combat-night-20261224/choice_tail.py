"""Re-open illustrative FULL action traces. No rollout. Choice indices are local."""
from nbase import *
from fixedexact import select
from ncp import csvtext
def main(mode='check'):
    assert mode in ('check','table')
    p=T/'fixed/f5';header=read(D/'FIRST-DIVERGENCE.json')
    assert fh(p/'switches.gz')==header['details']and fh(p/'matrix.gz')==header['matrix']
    f,m,w='N256m29','N256m36b96','W'
    example={2656,943,2064,6240,2040,7188}
    matrix={(z['rank'],z['arm']):z for z in read(p/'matrix.gz')if z['rank']in example and z['arm']in (f,m,w)}
    assert len(matrix)==18
    parts=[];cases=[];look={}
    for r in read(p/'switches.gz'):
        if r['rank']in example and r['base']==f:look[r['rank']]=r
        if not (r['act_base'].startswith('CombatResolveChoice ') and r['act_test'].startswith('CombatResolveChoice ')):continue
        n=r['acted']-r['segment']
        if not n+1==len(r['path_base'])==len(r['path_test']):continue
        assert r['path_base'][:n]==r['path_test'][:n]and r['path_base'][-1]!=r['path_test'][-1]
        parts.append({k:r[k]for k in ('rank','master','enc','base','test','tag','segment','acted','path_base','path_test','act_base','act_test','base_score','test_score','hp','win','pot')})
    assert set(look)==example
    for a in ('P',f,w):
        sub=[r for r in parts if r['base']==a]
        print(a,'terminal choice change',len(sub),sum(s['hp']for s in sub),sum(s['win']>0 for s in sub),
             sum(s['win']<0 for s in sub),Counter(s['enc']for s in sub),flush=True)
    wanted=defaultdict(dict)
    for (i,a),r in matrix.items():
        location=T/'fixed'/r['origin_run']/'receipts'/r['master'][:2]/(r['master']+'.gz')
        wanted[location][r['key']]=r
    for path,points in wanted.items():
        digest=fh(path)
        for ticket,body in select(path,points):
            r=points[ticket['key']];i=r['rank'];a=r['arm']
            assert r['file']==digest and body['verified']and body['verification']=='FULL'
            t=body['world']['tape'];assert sig(t)==r['tape']
            y=body['proof']['settlement'];assert y['hp']==r['end']and y['potions']==r['drink']
            assert body['proof']['trace']['world']==r['seed']
            detail=look[i];s=detail['segment'];event=detail['acted']
            if i in (2656,943,2064):assert s==0
            logs=body['world']['search_log']
            begin=max(l['step'] for l in logs if l['step']<=s)
            stop=min([l['step']for l in logs if l['step']>s]+[len(t)])
            v,=[l for l in logs if l['step']==begin]
            prefix=t[begin:stop]
            opt=v.get('chance_override',v.get('chosen'))
            if opt is not None:assert prefix==v['options'][opt]['actions']
            score=v['scores'][opt]if 'scores'in v and opt is not None else None
            if a in (f,m):
                assert s==begin and prefix==detail['path_base'if a==f else'path_test']
                assert y['actions'][event]==detail['act_base'if a==f else'act_test']
                assert score==detail['base_score'if a==f else'test_score']
            cases.append(dict(rank=i,master=r['master'],enc=r['enc'],arm=a,entry_hp=r['entry_hp'],settled=r['end'],bottles=r['drink'],
                commitment_start=begin,turn=v['turn'],direct=int(opt is None),chosen=prefix,score=score,compare_at=event,
                action=y['actions'][event],whole_tape=r['tape'],origin=r['origin_run'],file=digest))
    assert len(cases)==18
    for label,rows in [('CHOICE-LAST',parts),('CHOICE-EXAMPLES',cases)]:
        rows.sort(key=lambda r:(r['rank'],r.get('base',r.get('arm'))))
        dest=D/(label+'.csv');export=csvtext(rows).encode('utf-8')
        if mode=='table':put(dest,export)
        assert dest.read_bytes()==export
        print(label,len(rows),sha(export))
if __name__=='__main__':main(*sys.argv[1:])
