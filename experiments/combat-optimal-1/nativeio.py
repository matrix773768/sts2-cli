from base import *
class Lab:
    def __init__(self,label='v1'):
        self.p=subprocess.Popen([native(label),'lab'],stdin=-1,stdout=-1,bufsize=0)
    def __call__(self,**kw):
        self.p.stdin.write(raw(kw)+b'\n')
        return orjson.loads(self.p.stdout.readline())
    def start(self,s):return self(seed=s,init=True)[0]
    def close(self):
        self.p.stdin.close()
        assert self.p.wait()==0
if __name__=='__main__':
    lab=Lab()
    for seed in range(8):
        f=lab.start(seed)
        if seed==0:print(f)
        else:print(seed,f["menu"],f["board"].get("enemies"))
    lab.close()
