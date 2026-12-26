"""Post-lock chance-only ablation. No changes to selection or to the nominee."""
from frozen import *
import law
def main():
    locked();CFG['T8']=(4,8,50,1)
    run('curve','chance',['T8'],panel('dev')+panel('new'))
    for n,r in inputs().items():
        q=read(Zs/f'chance/{n}-T8.gz')['check']
        if q['unresolved']:
            u=Engines('audit')
            try:data=u.ask(msg(r['st'],r['mask'],CFG['T8']))
            finally:u.close()
            ans=law.value(r,map(int,data.split()))
            assert abs(float(F(ans['unfinished']))-q['unresolved'])<1e-20
            assert abs(float(F(ans['paid']))-q['policy'])<1e-8
            puts(f'law/{n}-T8.gz',dict(ans,id=n,arm='T8',stream=sha(data)))
if __name__=='__main__':main()
