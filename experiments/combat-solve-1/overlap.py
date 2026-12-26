"""No replacements. Report both predeclared entries and genuinely new public states."""
from ctxs import *
from statistics import mean
def load(p):return list(csv.DictReader(p.open(encoding='utf8')))
def key(r):return tuple(r[k]for k in ['deck','g','h','b','e','d','hp'])
def main():
    prior={key(r):r['id']for r in load(D5/'STATES.csv')}
    allrows=load(Ds/'ROOTS.csv');times=load(Ds/'TIMING.csv')
    missing={r['id']for r in allrows if float(r['unfinished'])}
    report=[]
    for r in load(Ds/'STATES.csv'):
        if r['group']!='held':continue
        duplicate=prior.get(key(r),'')
        report.append(dict(id=r['id'],same=duplicate,complete=int(r['id']not in missing),
            novel=int(not duplicate),common_new=int(not duplicate and r['id']not in missing)))
        prior[key(r)]=r['id']
    table(Ds/'OVERLAP.csv',report)
    unique={z['id']for z in report if z['novel']};out=[]
    for life in [0,1,2]:
        for a in ['full','J','T1','H8','J25','T25','J75','T75','T8']:
            data=[z for z in allrows if z['id']in unique and z['arm']==a and str(life)in ('0',z['living'])]
            common=[x for x in data if x['id']not in missing];ids={x['id']for x in common}
            reg=[float(x['regret']) for x in common]
            obs=[x for x in times if x['arm']==a and x['id']in ids]
            row=dict(living=life,arm=a,unique=len(data),common=len(common),first=mean(float(x['first_regret'])for x in data),
                avg=mean(reg),worst=max(reg),cold_ms=sum(float(x['cold_ns'])for x in common)/1e6,
                cpu_ms=sum(float(x['cpu_ns'])for x in common)/1e6,paired_cpu_ms=sum(float(x['cpu_ns'])for x in obs)/2e6 if obs else '')
            out.append(row)
            if life==0 or a in ('J','T1'):print(life,a,len(common),round(row['avg'],6),round(row['worst'],5),round(row['cold_ms'],3),row['paired_cpu_ms'])
    table(Ds/'NOVEL.csv',out)
if __name__=='__main__':main()
