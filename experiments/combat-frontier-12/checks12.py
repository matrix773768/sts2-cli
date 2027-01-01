"""Executable fail-closed contracts on copies. Kept separate from match scoring."""
from lab12 import *
from questions12 import queries
from dataclasses import replace
import copy
def distinct(rows):
    ids={}
    for split,keys in rows:
        for v in keys:
            if ids.setdefault(v,split)!=split:raise ValueError('alias')
def independent(conditions,labels):
    if len(conditions)!=len(set(conditions)):raise ValueError('duplicate')
    if set(conditions)&set(labels):raise ValueError('overlap')
def validate_question(public,request,features,origin):
    if origin!='C' or request!=queries(public):raise ValueError('post-reveal')
    if set(features)!={'x','z','q'}:raise ValueError('unexpected column')
    if any(public[k]!=v for k,v in features['x'].items())or set(features['x'])!=set(public):raise ValueError('future state')
def enforce(condition):
    if not condition:raise ValueError('mismatch')
def exercise(fn,bad,ok):
    passed=fn(*ok);stamp=sig(str(passed))
    try:fn(*bad)
    except (ValueError,KeyError,AssertionError,RuntimeError,IndexError,FileNotFoundError)as e:
        assert stamp==sig(str(fn(*ok)))
        return dict(fault=sig(str(bad)),repaired=sig(str(ok)),reject=type(e).__name__,reason=str(e),accept=stamp)
    raise RuntimeError('mutation undetected')
def run():
    j=read(W/'training.json')
    assert j['start']==digest(W/'start.json')
    for k,v in j['inputs'].items():assert digest(ROOT/k)==v
    from measures12 import code
    t=read(W/'trace/uses.gz');assert t['counter']['swaps']>=4
    assert all(len(set(s['checks']))==1 for s in t['records'])
    bad={}
    def fault(tag,fn,a,b):bad[tag]=exercise(fn,a,b)
    history=read(W/'history.json')
    assert len(history['runs'])==23
    p=W/'models/KB_120_full/value.pt'
    fault('missing_weights',digest,[p.with_suffix('.missing')],[p])
    verify=read(W/'reference.json')
    fault('public_parity',lambda x:enforce(x==verify['rows'][0]['tape']),['incorrect'],[verify['rows'][0]['tape']])
    fault('lock_sequence',lambda h:enforce(digest(W/'start.json')==h),['stale'],[j['start']])
    orig=rows(A/'SPLIT.csv')
    ids=[(r['group'],[r['aliases'],r['donor']])for r in orig]
    fault('donor_alias',distinct,[ids+[('mutant',ids[0][1])]],[ids])
    a=read(W/'p4_dev.gz')[0]['trials'][0][1]
    keys=[r[1]for r in a];new=[b['key']for b in read(next((W/'trials/opportunity').glob('*')))['rows']if not b['a']]
    fault('duplicated_world',independent,[keys+keys[:1],new],[keys,new])
    fault('stream_overlap',independent,[keys,new+keys[:1]],[keys,new])
    b=read(W/'natural/dev/w0081Boss.gz')['records'][0]
    c=b['c'];d=b['nodes'][0]['b'];q=queries(c);x=dict(x=c,z={},q=q)
    ok=[c,q,x,'C']
    fault('post_reveal_leak',validate_question,[c,q,x,'D'],ok)
    fault('hidden_swap',validate_question,[c,q,dict(x,x=dict(c,hand=d['hand'])),'C'],ok)
    for name in ['time','rank','future_order']:
        fault(name,validate_question,[c,q,{**x,name:0},'C'],ok)
    for g in range(1,7):
        for key in ['horizon','target','damage']:
            moved=[a._replace(**{key:getattr(a,key)+1})if a.family==g else a for a in q]
            fault(f'Q{g}'+key,validate_question,[c,moved,x,'C'],ok)
    v=read(W/'review/relations.gz')
    row=v['pairs']['ordered'][0]['records'][0]
    fault('relation_cut',lambda a:enforce(abs(a-row['hp'])<.0002),[row['cut']],[row['hp']])
    ex=read(W/'review/chance.gz')
    fault('nonanticipation',lambda k:enforce(len(set(k))==1),[[1,2]],[[1,1]])
    mass=[a['p'] for a in ex['start'][0]['branches']]
    fault('measure_mass',lambda p:enforce(abs(sum(p)-1)<1e-9),[mass[1:]],[mass])
    trunc=read(W/'deepened.gz')
    fault('truncation',lambda s:enforce(s==trunc[0]['status'][1]['status']),['impossible'],['unknown'])
    sample=read(W/'p4_dev.gz')
    r=next(k for k in sample if k['delta'][1])
    v1=st.fmean(x[3]or 0 for x in r['trials'][0][1]);v2=st.fmean(x[3]or 0 for x in r['trials'][1][1])
    fault('sign_reversal',lambda d:enforce(d==v1-v2),[v2-v1],[r['delta'][1]])
    w=read(W/'offline/w.gz')
    t=next(x for x in w['results']if x['multi'] and x['results']['requery']['first_cost'])
    fault('multiple_solutions',lambda end:enforce(end in t['hits']),[0],[t['results']['requery']['tries'][-1][-1]])
    v=ex['start'][0]
    fault('variance_backup',lambda s:enforce(s==26),[10],[26])
    fault('joint_permute',lambda u:enforce(u<.0002),[max(read(W/'review/transfer.gz')['broken'])],[max(read(W/'review/bindings.gz')['errors'])])
    v=read(W/'models/KB_120_half/used.gz')
    key=read(W/'inputs/value_train/keys.gz')
    donors={key[i][2]for i in v['value']}
    ext=next(i for i,r in enumerate(key)if r[2]not in donors)
    fault('no_half_leak',lambda idx:enforce(all(key[i][2]in donors for i in idx)),[v['value']+[ext]],[v['value']])
    fault('seed_pairing',lambda id:enforce(id==120),[121],[120])
    w=read(W/'review/evidence.gz')
    save(W/'review/rejections.json',dict(bad=bad,evidence=w['faults']))
    print('reject',len(bad),len(w['faults']))
    sys.path.insert(0,str(B/'checks'))
    import verify12
    print(verify12.families(W,verify12.book()),verify12.training(W,verify12.book()),verify12.p4(W))
if __name__=='__main__':run()
