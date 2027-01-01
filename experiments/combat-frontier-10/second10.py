"""Verify all high-margin second choices and historical Joint after the arm rename."""
from bridge_f10 import *
from swap_f6 import paired
import gc,orjson,re
def main():
    verify('FINAL');verify('EXTRA')
    gc.disable()
    bank=book()
    selected={r['root']for r in rows(D/'TOP-TWO.csv') if int(r['high'])}
    found=[];data=[];worlds=set()
    for i,q in enumerate(get(W/'jobs/diagnose.gz')):
        k=q['root']
        if k not in selected:continue
        records=get(W/'labels/diagnose'/(k+'.gz'))['records']
        j=q['step'];b=prefix(bank[q['case']])
        with closing(h.port.Paired())as probe:
            for r in records:
                a=r['a'];path=q['prefix']+r['tape'];stop=j+len(q['words'][a])
                f=paired(probe,b,path,j,r['key'])
                assert f[-1]['settled']==r['hp'] and sig(f[j]['board'])==q['base']
                actions=[frame['detail'][idx]for frame,idx in zip(f[j:],path[j:])]
                assert sig([f[-1],actions])==r['proof']
                def paid(fs):return sum(max(0,b-a)for fr in fs for b,a in fr['paid'])
                cash=paid(f[j+1:stop+1]);late=paid(f[stop+1:])
                assert cash+late==r['paid']
                names=[]
                for t,word in enumerate(actions[:stop-j]):
                    if z:=re.search('hand_idx: ([0-9]+)',word):
                        c=f[j+t]['board']['hand'][int(z[1])];word=c['kind']+'+'*c['level']
                    names.append(word)
                board=f[stop].get('board',{})
                found.append(dict(root=k,a=a,u=r['u'],settled=r['hp'],early=cash,late=late,
                    ends=board.get('hp',''),enemy='+'.join(str(m['hp'])for m in board.get('enemies',[])),action='/'.join(names)))
                data.append(dict(root=k,a=a,u=r['u'],frames=f[j:]))
                worlds.add((k,r['u']))
    assert len(worlds)==32
    table('EXTREME',found);log(W/'extreme.gz',data)
    result=[]
    for r,b in get(H/'confirm.gz'):
        k=r['id']+'.gz';x=orjson.loads(gzip.decompress((W/'forward/Joint'/k).read_bytes()))
        y=orjson.loads(gzip.decompress((W9/'forward/Both'/k).read_bytes()))
        assert x['mode']=='Joint' and y['mode']=='Both'
        x['mode']='Both'
        assert truth7.semantic(x)==truth7.semantic(y)
        result.append(h.sig(truth7.semantic(x)))
    receipt=dict(old='Both',new='Joint',fullSemantic=len(result),digest=sig(result),highRoots=sorted(selected),worlds=len(worlds),extraVerified=len(found))
    log(D/'REFERENCE-CHECK.json',receipt);print(receipt)
if __name__=='__main__':main()
