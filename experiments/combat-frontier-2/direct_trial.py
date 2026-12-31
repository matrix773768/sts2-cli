"""Dev only. Direct resource trades and more ordinary continuation for nomination."""
import native_stage as ns
from native_stage import *
methods=['direct','simple','flat','price','more']
def config(style,version):
    if version=='third':
        return rule(style,direct=True,limit=7,stop=12,survey=12,layers=7,width=6,hands=12,pilot=14,
                    margin=.5,confirm=48,z=.4,pilot_z=.46,blend=.67)
    raise ValueError(version)
def go(tag,version,n,arms,lane=0,num=1):
    job=types.FunctionType(ns.pilot.__code__,dict(vars(ns),policy=config))
    job(tag,version,arms,n,lane,num)
def summarize(label,arms):
    table=[]
    for m in ['anchor/P','anchor/T',*arms]:
        records=[]
        for j,r in enumerate(select(47)):
            a=get('dev/anchor/T-'+r['id']+'.gz')['result']
            unit=get('dev/anchor/P-'+r['id']+'.gz')['result']['whole']
            p='dev/'+(m if m.startswith('anchor/')else label+'/'+m)+'-'+r['id']+'.gz'
            if not (OUT/p).is_file():continue
            b=get(p)['result']
            notes=[q[-1]['resource']for q in b.get('log',[]) if 'resource'in q[-1]]if not m.startswith('anchor/')else []
            k=sum(x['status']=='changed'for x in notes)
            s=dict(method=m,j=j,cell=r['cell'],hp=b['settled']-a['settled'],net=int(b['won'])-int(a['won']),ms=b['whole']/1e6,
                  factor=b['whole']/unit,scan=len(notes),tested=sum(x['status']in ('test','changed')for x in notes),k=k,
                  field=sum(x['status'].endswith('_gap')for x in notes),changed=int(k>0),multi=sum(bool(x.get('focus') and x['focus'][0])for x in notes))
            records.append(s)
        if not records:continue
        u=dict(method=m,n=len(records),**{t:sum(r[t]for r in records)for t in list(s.keys())[3:]if t!='factor'},
               maximum=max(r['factor']for r in records))
        print(m,len(records),[round(u[t],2)for t in ('hp','net','ms','maximum','scan','tested','k','field','changed','multi')])
        table.append(u)
    if len(table)==len(arms)+2 and all(x['n']==47 for x in table):save(D/f'{label.upper()}-DEV.csv',table)
if __name__=='__main__':
    if sys.argv[1]=='summary':summarize(sys.argv[2],sys.argv[3].split(',')if len(sys.argv)>3 else methods)
    else:go(sys.argv[1],sys.argv[2],int(sys.argv[3]),sys.argv[4].split(','),*map(int,sys.argv[5:]))
