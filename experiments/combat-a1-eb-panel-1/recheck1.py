"""Inspect resumed prefixes and compare preserved pre-assertion FULL proofs to the final attempt."""
from siteeb import *
def compare_attempts():
    m=get('manifest.json')
    before=sorted(map(read,(OUT/'resumptions').glob('*.json')),key=lambda a:a['at'])
    stops=sorted(map(read,(OUT/'faults').glob('*.json')),key=lambda a:a['at'])
    assert len(stops)==len(before)+2 and stops[0]['stage']=='collection'and stops[1]['index']==0
    for fail,run in zip(stops[2:],before,strict=True):
        assert "0<test['wall']<=timing['wall']"in fail['error']
        assert fail['index']==len(run['complete'])==run['count']
        assert [r['slot']for r in m['rows'][:run['count']]]==list(run['complete'])
        assert all(digest(native.baseline_file(s))==h for s,h in run['complete'].items())
    saved=sorted(map(read,(OUT/'resumptions').glob('*.gz')),key=lambda a:a['at'])
    assert len(saved)==len(before)-1
    for f,stop in zip(saved,stops[3:],strict=True):
        row=m['rows'][stop['index']]
        assert f['manifest']==digest(native.LOCK)and f['public']==row['public']
        elapsed=f['times']['timing']['wall'];after=f['engine']*1e9
        assert after>elapsed+100000
        proof=read(native.baseline_file(row['slot']))['result']['native']['proof']
        old=f['proof']
        for key in ('trace','settlement','counts','boundary','actual','outside'):assert proof[key]==old[key]
        for k in old['extra']:
            if k!='seconds':assert old['extra'][k]==proof['extra'][k]
        print('prior proof same','gap ms',round((after-elapsed)/1e6,6))
    print('preserved prefixes',[r['count']for r in before])
if __name__=='__main__':compare_attempts()
