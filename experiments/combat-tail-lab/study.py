"""Replay the public-only lab. No root label, outcome, cost or budget target in the query."""
from supervise import HERE,OUT,ROOT
import sys,json,gzip,hashlib,subprocess,time
from collections import Counter
from ctx8 import authorized
BIN=OUT/'target/release/tail-lab.exe'
def sha(data):return hashlib.sha256(data).hexdigest()
def cases():
    authorized()
    data=(OUT/'public.gz').read_bytes()
    assert sha(data)=='26ccd7e358252cd8a0d72e840310dc4d1fb1bc9bce898bcede9baaac10fbeb03'
    return json.loads(gzip.decompress(data))['rows']

def collect(v,cfg,compact=False):
    wire=' '.join(map(str,[*v['code'],*v['state'],len(v['path']),*v['path'],*cfg]))
    proc=subprocess.run([BIN, *(['--compact'] if compact else [])],input=wire+'\n',capture_output=True,text=True)
    rec=dict(j=v['j'],group=v['group'],rank=v['rank'],enemy=v['enemy'],cfg=cfg)
    if proc.returncode:
        print('error',v['j'],proc.stderr[-650:])
        return dict(rec,error=proc.stderr[-1200:])
    lines=proc.stdout.splitlines()
    assert lines.pop()=='end'
    for line in lines:
        if line.startswith(('N ','R ')):
            rec.setdefault('witness',[]).append(line)
            continue
        key,*values=line.split()
        rec[key]=list(map(int,values))
    return rec

def main(label,group,levels='2',limit='12000',lb='14000',fix='0',style='2',mode='both'):
    assert mode in ('both','compact')
    assert label.isalnum()
    d=OUT/label
    d.mkdir()
    group=group.split(',')
    entries=[v for v in cases() if 'all' in group or v['group'] in group or str(v['j']) in group]
    assert entries
    stamp=dict(binary=sha(BIN.read_bytes()),argv=sys.argv[1:],entries=[v['j']for v in entries])
    (d/'lock.json').write_text(json.dumps(stamp))
    start=time.monotonic()
    counts=Counter()
    for v in entries:
        for k in levels.split(','):
            cfg=list(map(int,[limit,lb,fix,k,style]))
            r=collect(v,cfg,mode=='compact')
            j=v['j']
            with gzip.open(d/f'{j}-{k}.gz','xt') as f:json.dump(r,f,separators=(',',':'))
            if 'error'in r:counts['error']+=1;continue
            plan=r['plan']
            low=r.get('lower',[0])[0]
            if 'verify' in r:
                u=r['repair'][5]
                counts['closed' if u<=low+2*10**9 else 'wide']+=1
                print(j,k,plan[0],plan[1],round(plan[-1]/1e9,3),round(u/1e9,3),round(low/1e9,3),r['verify'][:5])
            else:
                counts['open']+=1
                print(j,k,'open',plan[:5])
    print(counts,round(time.monotonic()-start,3))
if __name__=='__main__':main(*sys.argv[1:])
