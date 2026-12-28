"""Native control probes on already listed dev entries."""
from hardships import *
def passes(keys):
    w=env()
    import gates8
    v=fresh();pr=gates8.Probe('g3')
    try:
        for key in keys:
            p=v[key]['prefix']
            f,=pr(seed=p['seed'],prefix=p['prefix'],init=True)
            states=[f]
            assert f==v[key]['frame']
            while 'board' in f and len(states)<25:
                b=f['board']
                a=f['detail'].index('EndTurn') if 'EndTurn' in f['detail'] else 0
                print(key,b['turn'],b['hp'],b['enemies'][0]['intent'],b['enemies'][0]['attack'],b['enemies'][0]['block'],b['enemies'][0]['powers'],b['powers'])
                f,=pr(actions=[a]);states.append(f)
            save('passes/'+key+'.gz',states)
    finally:pr.close()
if __name__=='__main__':passes(sys.argv[1:])
