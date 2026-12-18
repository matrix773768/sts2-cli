from review1 import *
def run(phase):
    safe(True);p=Z/phase
    names={W:WEIGHT['hash'],**{k:v['hash'] for k,v in read(p/'frozen.json')['models'].items()}}
    order=load(read(p/'test.json')['slate']);raw=read(p/'arena.json')['raw']
    assert len(order)==len(raw)
    if phase=='pilot':
        init()
        for r,z in zip(order[:3],raw):
            a=inspect((r,z,names));print(len(a['answers']),flush=True)
        return
    assert read(p/'test.json')['frozen']==pin(p/'frozen.json')
    seq=[(r,b,names) for r,b in zip(order,raw)]
    keys={k:v for k,v in names.items() if k in (W,'G26121881','E26121881')}
    natural=obj(p/'natural.json.gz');rows=[(s,ref,keys) for s,ref,_,_ in natural['parents']]
    assert [t[0] for t in rows]==registry()['roles']['natural'][:locked()['runs']]
    tasks=[('solo',t) for t in seq]+[('journey',t) for t in rows]
    result,perf=runpool(tasks,check,init,(),workers=5,batch=32,late=True)
    report=dict(solo=result[:len(seq)],natural=result[len(seq):],arena=pin(p/'arena.json'),worlds=pin(p/'natural.json.gz'),order=pin(p/'test.json'),**perf)
    print(stable(p/'rechecked.json.gz',report))
def check(item):
    kind,arg=item
    return (inspect if kind=='solo' else whole)(arg)
if __name__=='__main__':run(sys.argv[1])
