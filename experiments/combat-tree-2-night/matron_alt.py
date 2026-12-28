"""The second solver compiles without dependencies, input files or primary results."""
from make2 import *
def alt(dst='second-1'):
    d=OUT/dst;d.mkdir(parents=True)
    save(d/'second.rs',local('matron_alt').encode())
    b.compile_one(d,'second',['second.rs','-C','overflow-checks=on','-o','second.exe'])
    v=subprocess.run([d/'second.exe'],stdout=-1,cwd=d,check=True).stdout
    print(v.decode())
    save(d/'out.json',dict(code=pin(d/'second.rs'),exe=pin(d/'second.exe'),lines=v.decode().splitlines()))
if __name__=='__main__':alt(*sys.argv[1:])
