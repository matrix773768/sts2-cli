"""Why the two value readers do not need the same number of memo entries."""
from make2 import *
def run(dst='mat2p'):
    src=OUT/'mat2a/second.rs';v=get('mat2a/out.json')
    assert digest(src)==v['code']
    s=patch(code(src),'    visit(Tmp{deck:h,mana:3,hits:0,guard:0,loss:0,now:a},&mut pool);',
        '''    visit(Tmp{deck:h,mana:3,hits:0,guard:0,loss:0,now:a},&mut pool);
    let all=pool.clone();
    pool.retain(|v|!all.iter().any(|w|v.future==w.future&&v.pay>w.pay&&v.damage<=w.damage));''')
    d=OUT/dst;d.mkdir(parents=True)
    save(d/'same.rs',s.encode())
    b.compile_one(d,'same',['same.rs','-C','overflow-checks=on','-o','same.exe'])
    lines=subprocess.run([d/'same.exe'],stdout=-1,cwd=d,check=True).stdout.decode().splitlines()
    save(d/'out.json',dict(code=pin(d/'same.rs'),exe=pin(d/'same.exe'),lines=lines))
    old=get('ml5/both22.gz')['rows']
    for x in lines:
        if x.startswith('V '):
            print(x)
            parts=x.split()
            assert parts[:5]==next(t.split()[:5]for t in v['lines']if t.startswith(' '.join(parts[:2])))
            print('main memo',sum(map(int,next(t.split()[2:]for t in old if t.startswith('M '+parts[1])))))
if __name__=='__main__':run(*sys.argv[1:])
