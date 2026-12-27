"""Non-reserved directed tests, including prior unresolved."""
from scope8 import *
def run(scan,label,ranks):
    preflight()
    rows=[read(Z/'schedule/early.json')['rows'][0]]
    for r,v in zip(read(Z/'census.gz'),read(Z/f'scan/{scan}.gz')['rows'],strict=True):
        if r['rank']not in ranks.split(','):continue
        assert not r['hold']and v['menu']and r['id']==v['key']
        rows.append(dict(key=r['id'],rank=r['rank'],area=r['area'],room=r['room'],donor=r['donor'],old=not r['bars']))
    assert len(rows)==1+len(ranks.split(','))
    save('schedule/'+label+'.json',dict(scan=scan,ref='retest',rows=rows))
if __name__=='__main__':run(*sys.argv[1:])
