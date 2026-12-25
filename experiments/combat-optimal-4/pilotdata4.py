from tables4 import *
def exhibits():
    out=[];e=[]
    for f in sorted((K/'pilot').glob('*.json')):
        i,a,t,m=map(int,f.stem.split('-'));v=read(f);r=v['stats']
        out.append(dict(i=i,a=a,t=t,mode=m,wall=v['wall']/1e9,cpu=v['cpu']/1e9,peak=v['peak']/1e6,bits=v['bits'],states=r[9],hands=r[2],legal_tested=r[4],merged=r[5],expanded=r[6],reveals=r[7],worst=gap(v),source=f.name,sha=hashfile(f)))
    for f in sorted((K/'early').glob('*.json')):
        x=read(f);i=x['i'];a=x['a'];t=x['t'];levels0=levels(i,a)[1]
        q=next(v for v in levels0 if v['root']=='worst'and v['threshold']=='E3')
        assert t==q['t']
        e.append(dict(i=i,a=a,t=t,prev_t=q['prev_t'],prev_gap=q['prev_gap'],worst=q['gap'],initial_s=q['wall_s'],cold_s=x['regenerated']['wall']/1e9,independent_s=x['cold']['wall']/1e9,force_s=x['audit']['wall']/1e9,graph=x['graph_file'],nodes=x['count'],entries=len(x['witness']),sha=x['graph_hash']))
    return dict(PILOT=out,EARLY=e)
if __name__=='__main__':
    for k,v in exhibits().items():table(k,v);print(k,len(v))
