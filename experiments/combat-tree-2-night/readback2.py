"""Cold inspection using only the public tree file format, not the host or search."""
from tnenv import *
import puretree,nodeview,treeproof
def readrows(name):
    return list(csv.DictReader((DOC/(name+'.csv')).open(encoding='utf8')))
def check():
    records=[];total=Counter()
    for folder,tables in [('raw',['TREE-COLD-INITIAL','TREE-COLD-NEW']),('extra',['COLD-EXTRA']),('rival',['COLD-RIVAL'])]:
        data=sum((readrows(name)for name in tables),[])
        for f in sorted((OUT/'cold'/folder).glob('*.gz')):
            guard()
            g=get(f)
            assert digest(OUT/g['build']/'full.exe')==g['executable']
            v=puretree.inspect(g)
            hits=[row for row in data if row['key']==g['key']and all(int(row.get(k,'')or '0')==n for k,n in v.items())]
            assert hits,(f,v)
            data.remove(hits[0]);total.update(v)
            records.append(dict(path=f.relative_to(OUT).as_posix(),digest=digest(f),**v))
        assert not data,(folder,len(data))
        print(folder,len(records),total['checks'],flush=True)
    treeproof.corrupt()
    assert len(records)==32 and total['checks']==153645
    simple=nodeview.inspect_file(DOC/'NODES.jsonl',OUT/'v32/full.exe',G1,'all')
    assert sum(simple.values())==6
    save('cold/last.json',dict(trees=records,stats=total,reader=pin(HOME/'puretree.py'),sample=simple))
    print(total,simple)
if __name__=='__main__':check()
