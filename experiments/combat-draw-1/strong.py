from lab import *
def run():
    verify()
    p=OUT/'micro';src=p/'packed.rs';exe=p/'packed.exe'
    text=(HOME/'overlap.rs').read_text().split('fn main(){')[0]+(HOME/'packed.rs').read_text()
    if not src.exists():write(src,text.encode())
    assert src.read_text()==text
    if not exe.exists():rustc(src,exe,'-A','warnings','-C','overflow-checks=on')
    k='micro/fast.txt'
    if not (OUT/k).exists():save(k,subprocess.check_output([exe]))
    rows=[]
    for line in (OUT/k).read_text().splitlines():
        _,deck,op,q,*data=line.split()
        rep,mid,p95,worst,wall,cpu=map(int,data)
        rows.append(dict(deck=deck,op=op,q=q,reps=rep,p50_ns=mid,p95_ns=p95,worst_ns=worst,wall=wall,cpu=cpu))
    export('PACKED.csv',rows)
    for item in table(DOC/'SIZES.csv'):
        info(item['deck'],{x['op']:x['p50_ns']for x in rows if x['q']==item['types']and x['deck']==item['deck']})
if __name__=='__main__':run()
