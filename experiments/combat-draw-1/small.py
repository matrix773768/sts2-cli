from lab import *
def main():
    verify()
    folder=OUT/'micro'
    folder.mkdir(exist_ok=True)
    target=folder/'overlap.exe'
    if not target.exists():rustc(HOME/'overlap.rs',target,'-C','overflow-checks=on')
    names=['toy','base','mixed','u12','u14']
    if not (folder/'timings.txt').exists():
        v=subprocess.check_output([target,folder])
        save('micro/timings.txt',v)
    checks=[];speeds=[]
    for line in (folder/'timings.txt').read_text().splitlines():
        kind,*v=line.split()
        if kind=='case':
            n,pairs,sub,terms,m=map(int,v)
            checks.append(dict(deck=names[len(checks)],types=n,pairs=pairs,index=sub,terms=terms,mass=m))
        else:
            deck,op,q,*v=v
            reps,p50,p95,worst,wall,cpu=map(int,v)
            speeds.append(dict(deck=deck,op=op,q=int(q),reps=reps,blocks=21,p50_ns=p50,p95_ns=p95,worst_ns=worst,
                total_wall_ns=wall,total_cpu_ns=cpu))
    export('MICRO.csv',speeds);export('SIZES.csv',checks);info(checks)
    for label in names:
        n=next(r['types']for r in checks if r['deck']==label)
        info(label,{v['op']:v['p50_ns']for v in speeds if v['deck']==label and v['q']==n})
    save('micro/check.json',dict(source=digest(HOME/'overlap.rs'),exe=digest(target),results=digest(folder/'answers.txt')))
if __name__=='__main__':main()
