"""Timing to first fully legal quote, action, value, or closed root."""
from opt import *
import online4
def timing():
    q=[];records=[]
    for p in sorted((J/'controls').glob('*.gz')):
        v=read(p);row={k:v[k]for k in ['s','i','a','n','level','loss','fallback','win']}
        row.update(cpu=v['cpu']/1e6,wall=v['wall']/1e6,layers=len(v['curve']))
        for k in ['legal','action','E3','state']:
            t=next((z for z in v['curve']if (z['U']!='inf'if k=='legal'else online4.hit(k,z))),None)
            row[k+'_t']=t['t']if t else ''
            row[k+'_ms']=t['cumulative']/1e6 if t else ''
        q.append(row)
        for z in v['curve']:
            records.append(dict(n=v['n'],i=v['i'],a=v['a'],stop=v['level'],**{k:z[k]for k in ['t','wall','cpu','cumulative','cpu_total','L','U','epsV','epsA','peak','forced','mass','action']}))
    sheet('CONTROLS',q);sheet('CURVE',records)
    proto=[]
    for p in sorted((J/'proto/v01').glob('*.gz')):
        x=read(p);proto.append(dict(n=x['n'],i=x['i'],a=x['a'],t=x['config']['depth'],loss=x['loss'],fallback=int(x['fallback']),wall=x['wall']/1e6,cpu=x['cpu']/1e6,work=x['work'],peak=x['peak']))
    sheet('V01',proto)
    for level in ('B1','state','legal','E3'):
        v=[r for r in q if r['level']==level];print(level,len(v),sum(x['fallback']for x in v),sum(x['loss']for x in v)/len(v),round(sum(x['wall']for x in v)/len(v),3),[sum(r[k+'_t']!=''for r in v)for k in ('legal','action','E3','state')])
    for t in (3,4,5):
        v=[r for r in proto if r['t']==t]
        print(t,len(v),sum(x['fallback']for x in v),sum(x['loss']for x in v)/len(v),round(sum(x['wall']for x in v)/len(v),3))
if __name__=='__main__':timing()
