"""Pace nested checkpoints without consulting any outcomes."""
from lab10 import *
def step(tag,n):
    items=get(W/(tag+'.gz'))[:n]
    return all((W/'labels'/tag/(x['root']+'.gz')).is_file()for x in items)
if __name__=='__main__':
    for n in (128,256,512,1024):
        while not(step('train',n) and step('dev',96)):
            guard(False);time.sleep(15)
        tick('fit'+str(n),True)
        subprocess.run([sys.executable,'-u','-B',str(E/'learn_f10.py'),str(n)],check=True,cwd=E)
        tick('fitted'+str(n))
