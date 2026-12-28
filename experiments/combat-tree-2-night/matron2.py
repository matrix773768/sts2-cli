"""Only start and prior public counters of a single already opened developer encounter."""
from make2 import *
import re,time
def root():
    v=get('south/59_7-Press.gz')['initial']
    assert v['code'][:3]==[204,9,8]
    return (' '.join(map(str,v['code']+v['state']))+'\n').encode()
def build(tag='ml1'):
    d=OUT/tag
    d.mkdir(parents=True)
    base='v55c';src=OUT/base;f=src/'libcombat_math_engine.rlib';z=get(base+'/build.json')
    assert pin(f)==get('lot/v55c/build.json')['lib'] and pin(src/'experiment.rs')==z['source']
    piece=local('lot').split('fn main()')[0]
    basecode=code(src/'experiment.rs')
    for func in ('load_game','read_state','write_state','advance'):
        piece+=re.search(r'(?ms)^fn '+func+r'\(.*?^\}',basecode).group()+'\n'
    piece+=local('matron_front')+'\n'
    if (HOME/'src/matron_value.rs').exists():piece+=local('matron_value')+'\n'+local('matron_policy')
    save(d/'proof.rs',piece.encode())
    b.compile_one(d,'proof',['--extern','combat_math_engine='+str(f.resolve()),'proof.rs','-o','proof.exe'])
    save(d/'proof.json',dict(code=pin(d/'proof.rs'),exe=pin(d/'proof.exe'),lib=pin(f),start=sha(root())))
def run(tag='ml1',n='8',kind='scan',name=''):
    spec=get(tag+'/proof.json');d=OUT/tag
    assert sha(root())==spec['start']and pin(d/'proof.exe')==spec['exe']
    at=time.time()
    p=subprocess.Popen([d/'proof.exe',n,kind],cwd=d,stdin=-1,stdout=-1)
    p.stdin.write(root());p.stdin.close()
    lines=[]
    for line in p.stdout:
        text=line.decode().strip()
        if text.startswith('T ')or text.startswith('L ')or text.startswith('V ')or text.startswith('F '):print(text,flush=True)
        lines.append(text)
    assert p.wait()==0
    save(d/((name or kind+n)+'.gz'),dict(time=time.time()-at,kind=kind,N=int(n),rows=lines))
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
