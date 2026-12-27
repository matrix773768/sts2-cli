"""Admit the frozen public starts again. Never export a label or a real future to the solver."""
from supervise import OUT, ROOT, HERE
from admission8 import final_admit8
from inter8 import frames, read, worker8, bind8, hashfile, key, D, Z, libs, sha, raw, quote
import csv, json, gzip
from collections import Counter

def table(name):
    with (D/(name+'.csv')).open(encoding='utf8') as f:
        return list(csv.DictReader(f))

def main():
    release=read(D/'DOMAIN.json')
    assert release['data']==hashfile(D/'SCOPE.csv')
    assert release['addendum']==hashfile(HERE.parent/'combat-solve-8/admission8.py')
    tag=release['tag']
    assert read(Z/f'build/{tag}/meta.json')['source']==libs()
    assert hashfile(Z/f'build/{tag}/service.exe')==release['binary']
    bind8()
    base=read(Z/'stops/primary.gz')
    assert base['tag']==tag and release['arm']==base['arm']=='r'
    prior=table('FINAL-CERT')
    hard={int(x['j']) for x in table('HARD-PRICE')}
    known={int(x['j']) for x in prior if x['finite_certificate']=='1'}
    assert len(known)==64 and len(hard)==24 and not (known&hard)
    todo={x['rank']:x for x in base['rows'] if x['status']=='eligible'}
    assert len(todo)==sum(x['status']=='eligible' for x in base['rows'])
    rows=[]
    with worker8(tag) as u:
        for (r,f),a in zip(frames(),read(Z/'gates.gz'),strict=True):
            if r['rank'] not in todo: continue
            v=todo.pop(r['rank'])
            i=v['j']
            assert prior[i-1]['rank']==v['rank'] and v['key']==key(r)
            bad,g=final_admit8(r,f,a,u)
            assert not bad and g is not None and list(g.code)==v['code'] and list(map(str,g.init))==v['state']
            assert not g.init[124]
            path=quote(g,g.init,u,'r',0)[0]['path']
            assert path==v['path']
            rows.append(dict(j=i,rank=v['rank'],enemy=r['enc'],room=v['room'],code=v['code'],state=v['state'],
                        path=path,group='known' if i in known else 'hard' if i in hard else 'extra'))
    assert not todo and {x['j'] for x in rows}>=known|hard
    report=dict(binary=release['binary'],tag=tag,pins={p.name:hashfile(p) for p in
                (D/'DOMAIN.json',D/'FINAL-CERT.csv',D/'HARD-PRICE.csv',Z/'stops/primary.gz')},
                rows=sorted(rows,key=lambda x:x['j']))
    data=gzip.compress(raw(report),mtime=0)
    p=OUT/'public.gz'
    if p.exists(): assert p.read_bytes()==data
    else:
        with p.open('xb') as f: f.write(data)
    print('admitted',Counter(v['group']for v in rows),sha(data))
if __name__=='__main__':main()
