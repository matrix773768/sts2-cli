"""Frozen old rule cores, exact price checks of the unmodified entry points."""
from f9 import *
import wire8 as w,price8 as p,windows8 as f
exe=W/'bin/q3.exe'
def main():
    verify('RANK')
    proofs=[]
    for a in (3,6,19,24):
        b=p.pack(p.op.deck(a));pairs=p.PAIRS[:4]
        s=w.line(w.DUAL,w.sea(24),pairs[0],b-64**3,b,mode='loop',vanish=63<<18,extra=[x for q in pairs[1:]for x in q],reverse=True)
        result=subprocess.check_output([exe],input=s.encode())
        old=gzip.decompress((U/f'long/D21/{a}-0-4.gz').read_bytes())
        canonical=lambda raw:sorted(l for l in raw.splitlines()if l.startswith(b'P '))
        assert canonical(old)==canonical(result)
        reader=io.BytesIO(result)
        for pair in pairs[::-1]:p.exact(a,pair,reader)
        proofs.append(dict(build=a,n=4,public=len(canonical(result)),proof=hashlib.sha256(result).hexdigest()))
        print(proofs[-1],flush=True);tick('regress')
    rows0=rows(V/'PINS.csv');out=Counter()
    for r in rows0:
        a=int(r['deck'],16);hp,z,d=[int(r[i])for i in ('hp','z','detail')]
        data=subprocess.check_output([exe],input=w.pinrow(a,hp,z,d).encode())
        cost,count=f.audit(data,f.ex.Table(f.ex.tokens(a),12),hp,z)
        assert cost==F(r['cost'])
        out.update(count)
        if d==2:guard()
    print(out)
    log(D/'REGRESS.json',dict(dual=proofs,pin=len(rows0),total=out))
if __name__=='__main__':main()
