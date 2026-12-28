"""External mathematical executor. Extract only table decoding and action replay."""
from make2 import *
import re
def compilelot(dst='lot',tags='v55c,w5,w6,h2'):
    for tag in tags.split(','):
        src=OUT/tag
        f=src/'libcombat_math_engine.rlib'
        d=OUT/dst/tag
        if(d/'build.json').exists():continue
        d.mkdir(parents=True)
        code0=code(src/'experiment.rs')
        assert pin(src/'experiment.rs')==get(src/'build.json')['source']
        methods=[]
        for func in ('load_game','read_state','write_state','advance'):
            methods.append(re.search(r'(?ms)^fn '+func+r'\(.*?^\}',code0).group())
        t=local('lot')+'\n'+'\n'.join(methods)
        assert 'Head' not in t and 'Net' not in t
        save(d/'check.rs',t.encode())
        b.compile_one(d,'check',['--extern','combat_math_engine='+str(f.resolve()),'check.rs','-o','check.exe'])
        print(tag,save(d/'build.json',dict(exe=pin(d/'check.exe'),lib=pin(f),src=pin(d/'check.rs'))))
if __name__=='__main__':compilelot(*sys.argv[1:])
