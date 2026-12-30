"""Post-experiment integrity checks, peak and cut diagnostics."""
from performance import *
def peak_run():
    # Probe the largest case on a fresh process. Capture output continuously.
    p=W/'peak-29.txt'
    with p.open('wb')as f:
        with subprocess.Popen([W/'front.exe','eval','6','10','76','25','7','1','A1,time,A2,clock,K7'],stdout=f)as z:
            pk=0
            while z.poll()is None:
                try:pk=max(pk,peak(z))
                except AssertionError:pass
                time.sleep(.12)
            assert z.returncode==0
    def clean(path):
        data=[]
        for r in csv.reader(path.open()):
            if r[0]=='VALUE':r[18]=r[-1]=''
            if r[0]=='ORACLE':r[4]=''
            data.append(r)
        return data
    assert clean(p)==clean(W/'X-29-7-25.txt')
    print('peak',pk)
    dump(D/'PEAK.json',dict(cell=29,horizon=7,depth=25,working_set_peak=pk,replayed=True))
def audit():
    r=rows(D/'CUTS.csv')
    assert max(abs(float(t['max_reference_error']))for t in r)<1e-8
    for t in r:
        if int(t['depth'])in (16,25):assert float(t['max_unfinished'])==0
    assert len(rows(D/'OPENINGS.csv'))==132
    assert all(float(x['err'])<1e-8 for x in rows(D/'OPENINGS.csv'))
    for tag,count in [('M',330),('L',56),('X',68),('Matched',9)]:
        batch=rows(D/f'RESULTS-{tag}.csv')
        assert len(batch)==count,(tag,len(batch))
        for x in batch:
            assert float(x['unfinished'])==0
            r=float(x['regret'])
            assert abs(r-float(x['miss'])-float(x['rank']))<1e-8
            assert abs(r-float(x['loss'])+float(x['ref']))<1e-8
            assert r>=-1e-8
            vals=[float(x[f'kill{t}'])for t in range(2,9)]
            assert vals==sorted(vals) and 0<=vals[0]<=vals[-1]<=1
    assert len(rows(D/'NATIVE.csv'))==24
    for name in ['RECHECK-3','RECHECK-4']:
        assert all(float(x['diff'])<1e-8 and x['reject']=='3' for x in rows(D/(name+'.csv')))
    print('summary and independent replay checks passed')
if __name__=='__main__':globals()[sys.argv[1]]()
