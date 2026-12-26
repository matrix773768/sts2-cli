from ctxss import *
from measure import ask,inputs,CFG
from machine2 import clock2,cost2
def compat():
    data=inputs()
    pool=[Engines('curve'),Enginess('ju'),Enginess('jd')]
    out=[]
    try:
        for i,k in enumerate(['P00','P08','P11','N00','P06','N02']):
            v=data[k];samples={}
            for j in range(3):
                z=(j+i)%3;u=pool[z]
                a=clock2(u);q=ask(u,v['st'],v['mask'],CFG['J'],0);end=clock2(u)
                samples['JUD'[z]]=dict(q=q,**cost2(a,end))
            row=dict(name=k,i=v['st'][0][0],mask=v['mask'],runs=samples)
            prev=read(Zs/f'curve/{k}-J.gz')['cold']
            for key in ('estimate','path','states','edges','picks','kept','menu'):
                assert all(q['q'][key]==prev[key] for q in samples.values()),(k,key)
            print(k,prev['path'],prev['estimate'],[samples[z]['q']['ns']for z in 'JUD'])
            out.append(row)
    finally:
        for u in pool:u.close()
    putss('compat.gz',out)
if __name__=='__main__':compat()
