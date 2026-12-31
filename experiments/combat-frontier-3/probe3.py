from lab3 import *
class Planner:
    def __init__(self,tag,trace):
        base=HOST/'build'/tag
        pin=get(base/'pin.json');exe=base/'planner.exe'
        assert digest(exe)==pin['sha'] and digest(base/'input.json')==pin['input']
        trace.parent.mkdir(parents=True,exist_ok=True)
        self.log=trace.open('xb')
        self.p=subprocess.Popen([exe],cwd=base,stdin=-1,stdout=-1,stderr=self.log)
    def ask(self,v):
        self.p.stdin.write(orjson.dumps(v)+b'\n');self.p.stdin.flush()
        return orjson.loads(self.p.stdout.readline())
    def close(self):
        self.p.stdin.close();code=self.p.wait();self.log.close();assert not code
def test():
    guard(True)
    with fac.closing(Planner('pre',W/'smoke.log'))as b:
        for j,r in enumerate(roster('dev')[:12]):
            q=get(W/f'prefix/{j}.gz')
            z=b.ask(q)
            if 'error'in z:print('failure',j);continue
            old=fac.prior('dev/anchor/T-'+r['id']+'.gz')
            board=z['board']
            assert old['enc']==z['enc'] and old['entry']==board['hp']
            print(j,old['enc'][0],z['checks'],board['hp'],board['energy'],len(z['visible'][1]),[e['attack']for e in board['enemies']],round(z['ms'],1),flush=True)
            record(W/f'observed/{j}.gz',z)
if __name__=='__main__':test()
