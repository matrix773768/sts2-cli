"""Separate transfer summaries. Report actual counts plus equal-encounter averages."""
from transfer5 import *
def report():
    raw_rows=list(spec.read(DOC/'TRANSFER.csv'))
    assert len(raw_rows)==92*6*3
    assert len({(x['master'],x['a'],x['arm'])for x in raw_rows})==len(raw_rows)
    out=[];fatal=[]
    for i in [None,*ORDER]:
        for a,label in TAGS.items():
            rs=[r for r in raw_rows if int(r['a'])==a and (i is None or int(r['i'])==i)]
            nn=len(rs)//3
            def data(k,f):return [int(r[f])for r in rs if r['arm']==k]
            def sm(k,f):return sum(data(k,f))
            def avg(k):
                arms=[r for r in rs if r['arm']==k]
                return sum(int(r['loss'])/(4*(20 if int(r['i'])==7 else 24)if i is None else nn)for r in arms)
            r=dict(i=i if i is not None else 'balanced',a=a,cards=label,n=nn)
            for k in 'PWX':
                r.update({k+'_loss':avg(k),k+'_death':sm(k,'death'),k+'_cpu_s':sm(k,'cost')/1e9,k+'_wall_s':sm(k,'wall')/1e9})
            r.update(p=avg('P')-avg('X'),w=avg('W')-avg('X'),XoverP=sm('X','cost')/sm('P','cost'),fallback=sm('X','fallback'),
                max_wall=max(data('X','wall'))/1e9,max_states=max(data('X','max_pre')),visits=sm('X','work')/nn,
                mean_active_cache=sum(data('X','max_pre'))/nn,draws=sm('X','draw'),payment=sm('X','actionV'),double_type=sm('X','actionP'))
            out.append(r)
            if i is None:print(label,*[round(r[col],3)for col in ('p','w','XoverP','visits','mean_active_cache','max_wall')])
    for r in raw_rows:
        if int(r['death'])or int(r['fallback']):
            x=read(J/f"transfer/rows/{r['master']}-{r['a']}.gz")
            fatal.append({k:r[k]for k in ['i','a','arm','master','actionV','fallback','death','steps']}|{k:x[k]['loss']for k in 'PWX'})
    sheet('MIGRATION',out);sheet('MIGRATION-REVIEW',fatal)
if __name__=='__main__':report()
