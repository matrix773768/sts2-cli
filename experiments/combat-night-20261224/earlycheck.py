"""Independent ordered identity, no FULL claim on cut records. Strict on root contracts and all scored options."""
from nbase import *
def check(tag):
    path=T/'roots'/tag;done=read(path/'done.gz')
    assert fh(path/'lock.json')==done['lock']
    trial=read(path/'lock.json');meter=defaultdict(Counter);matched=0
    for k,r in done['files'].items():
        i=int(k);f=path/f'items/{i//128:04d}/{i}.gz'
        assert fh(f)==r[0];msg=read(f);data=msg['data']
        if not data:continue
        for name,cfg in trial['cfg'].items():
            mode=cfg.get('night');cap=cfg['cap']
            if mode not in (19,28,29,30)or cap not in (192,2816):continue
            old='W'if cap==2816 else 'P'
            src=data[old];alt=data[name]
            for key in ('position','chosen','idx','lead','alternative','tie','ref','replaced','reveals','stats','witness'):
                assert src.get(key)==alt.get(key),(k,old,name,key)
            assert src['outcomes']==alt['outcomes'],(k,old,name)
            for key in ('b','c','calls','crows','lanes','licenses','more'):
                assert src['bill'][key]==alt['bill'][key],(k,old,name,key)
            n=src['stats']['duplicates'];n0,tests,states,b=alt['lookup']
            assert n0==len(src['outcomes'])+(0 if mode==29 else n)
            if i<trial['detail']:
                a=read(path/'full'/f'{i}-{name}.gz');z=read(path/'full'/f'{i}-{old}.gz')
                ax=a['world']['search_log'][0];zx=z['world']['search_log'][0]
                for key in ['submission','options','prefixes','scores','co','stats','chosen','chance_override']:
                    assert ax.get(key)==zx.get(key),(k,old,name,key)
                x=ax['nplan']
                if mode>=29:assert x['repeats'][1]==n
                assert x['tail'][1]<=x['tail'][0]
                matched+=1
            meter[name].update(n=1,expanded=src['stats']['steps'],state_dup=n,accepted=len(src['outcomes']),full_state_tests=states,
                json_equal_tests=tests,shadow=n*(mode==30),skipped=n*(mode==29))
            for part,p in [('orig',src),('new',alt)]:
                meter[name].update({part+key:p['bill'][key]for key in ['strategy','proposal','cycles','genwall','wall']})
    assert meter
    for k,v in meter.items():
        print(tag,k,v['n'],v['skipped'],*[round(v['new'+key]/v['orig'+key],4)for key in ['strategy','proposal','cycles','genwall','wall']])
    put(path/'exact.json',dict(ledger=fh(path/'done.gz'),code=fh(Path(__file__)),audit=matched,prices=meter))
if __name__=='__main__':
    for s in sys.argv[1:]:check(s)
