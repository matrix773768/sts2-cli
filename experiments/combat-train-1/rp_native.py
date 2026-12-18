from arena import *
def main():
    guard()
    gp,=(R/'pilot').glob('fast*/report.json')
    p=read(gp);base={**p['initial'],**{a:v['ckpt'] for a,v in p['runs'].items()}}
    refs={k+str(i):v for i in range(2) for k,v in base.items()}
    entries=allocate(obj(R/'pilot/parents.json.gz'),refs,int(sys.argv[1]))
    dest=R/'pilot'/f'native{time.time_ns()}'
    plan=put(dest/'plan.json',dict(models=refs,entries=entries,pilot=pin(gp),version=code()))
    results=run(dest,entries,refs,int(sys.argv[2]))
    print(put(dest/'full.json',dict(plan=plan,**results)),results['seconds'],flush=True)
if __name__=='__main__':main()
