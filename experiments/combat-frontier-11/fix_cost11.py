"""Re-derive only the PlanE counter split from unchanged raw logs. No policy change."""
from measure11 import *
def main():
    for g,prefix,front in [('hard','','forward'),('short','SHORT_','brief')]:
        path=D/(prefix+'COST.csv');r=rows(path);f=next(x for x in r if x['method']=='PlanE')
        if 'evidence_used'in f:continue
        out=Counter()
        for i,(v,b) in enumerate(read(H/f'panel-{g}.gz')):
            out.update(tall(getfight(v['id'],front,'PlanE',i%2)))
        assert int(f['used'])==out['used']+out['evidence_used']
        put(H/('combined_'+path.name),path.read_bytes())
        for v in r:v['evidence_used']=0
        f.update(used=out['used'],evidence_used=out['evidence_used'])
        stream=io.StringIO()
        w=csv.DictWriter(stream,fieldnames=sorted(set(r[0])-{'method'}),lineterminator='\n')
        keys=['method',*w.fieldnames]
        writer=csv.DictWriter(stream,fieldnames=keys,lineterminator='\n')
        writer.writeheader();writer.writerows(r)
        path.write_bytes(stream.getvalue().encode())
        print(path.name,out['used'],out['evidence_used'])
if __name__=='__main__':main()
