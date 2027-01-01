"""Reject edited submissions, resource evidence and paired prefixes using only in-memory copies."""
from cold_f9 import *
def reject(fn,*args):
    try:fn(*args)
    except AssertionError:return 1
    raise AssertionError('alteration accepted')
def root(m,z,ref):
    o=m['o'];n=o['n']
    assert z['a'] in m['test'] and z['key']==751810000000000+1000000*n+7919*z['u']
    assert z['tape'][:len(o['words'][z['a']])]==o['words'][z['a']]
    assert z['u']==0 and z['hp']==ref[-1]['settled'] and h.sig(ref[-1])==z['finish']
    assert o['prefix']+z['tape']==[f['index']for f in ref[1:]]
def main():
    verify('FINAL')
    count=Counter();cases=[]
    for n in (21,22,38,73):
        p=get(W/f'paired/{n}.gz');m=p['plan']
        for k in ('D0E0','D1E1'):
            x=m['best'][k];ref=get(W/f'example/{n}-{x}.gz')
            alt=copy.deepcopy(next(a for a in p['trials']if a['a']==x and a['u']==0))
            root(m,alt,ref)
            alt['key']+=1;count['ticket']+=reject(root,m,alt,ref)
            alt['key']-=1;alt['tape'][0]+=1;count['prefix']+=reject(root,m,alt,ref)
            alt['tape'][0]-=1;alt['hp']+=1;count['hp']+=reject(root,m,alt,ref)
    for q,b in get(H/'confirm.gz'):
        name=q['id']
        z=get(W/'forward/Both'/(name+'.gz'))
        choices=[s['f6']['result7']for s in z['result']['world']['search_log']if s['f6'].get('result7',{}).get('join8',{}).get('differences')]
        edits=[a for a in choices if a['pick']!=a['join8']['previous']]
        if not edits and len(cases)>=4:continue
        if not choices:continue
        w=get(W/'review'/(name+'.gz'))
        r=next(row for row in w['rows']if row['mode']=='Both')
        pr=w['witness'][r['shared']]
        def valid():return tr.validate_native(z,pr,check)
        assert valid()==r['counts']
        tape=z['result']['world']['tape'];tape[0]+=1
        count['action']+=reject(valid);tape[0]-=1
        j=(edits or choices)[0]['join8']
        first=next(iter(j['differences']))
        j['differences'][first]+=1
        count['margin']+=reject(valid);j['differences'][first]-=1
        item=next((r for col in j['columns']for r in col.values()if 'states'in r),None)
        if item:
            before=item['states'];item['states']=6001;count['limit']+=reject(valid);item['states']=before
            item['due']+=0.25;count['due']+=reject(valid);item['due']-=0.25
        assert valid()==r['counts']
        cases.append(dict(id=name,edits=len(edits)))
    assert len(cases)>=4 and count['action']==count['margin']==len(cases)
    info=dict(cases=cases,rejected=count,reviewed=len(cases),edits=sum(c['edits']for c in cases))
    print(info);log(D/'TAMPER.json',info)
if __name__=='__main__':main()
