from native5 import *
p=start(sys.argv[1])
for k in range(*map(int,sys.argv[2:])):
    q=get(f'prefix/{k}.gz')
    s=ask(p,q);v=s.get('now',{})
    print(k,len(q['actions']),s.get('error'),s.get('out'),len(s['fights']),s['fights'][-1],v.get('act'),v.get('hp'),v.get('phase'),v.get('menu',[])[:2])
assert close(p)==0
