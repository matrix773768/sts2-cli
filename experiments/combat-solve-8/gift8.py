"""Mixed printed / offered attacks after growth, full hand and depletion."""
from auto8 import *
import copy
def attempt(p,u,x,v,mode):
    f,=p(**x);g=Game8(f);s=g.init;tape=[];classes=[];offers=[];pre=mode==1;lift=mode==2;picked=False
    for j in range(34):
        b=f['board'];menu=compare8(g,s,u,f);choices=[]
        for a,i in menu.items():
            d=f['detail'][i]
            if not d.startswith('PlayCard'):continue
            c=b['hand'][int(re.search(r'\d+',d).group())]
            if c['kind']=='Rampage':choices.append([dict(c['variables']).get('RampageDamage',0),c['cost'],a])
        classes.append([len(b['hand']),choices,list(g.growth)])
        if lift:a=82;lift=False
        elif s[27]==18:
            assert b['choice']['options'][v['pick']][0]==v['name']
            a=98+v['pick'];picked=True;offers.append(len(b['hand']))
        elif not picked and (not pre or not choices):a=82
        elif choices:
            a=min(choices,key=lambda z:(z[1],-z[0]))[2];pre=False
        else:a=0
        i=menu[a];nf,=p(actions=[i])
        y,c,w,d=edge8(g,s,a,u,b['hp'],nf)
        tape.append([sha(raw(f)),a,i,c,str(w),str(d),sha(raw(nf))])
        if y is None:break
        s,f=y,nf
    assert picked
    return dict(x=x,tape=tape,classes=classes,offers=offers)
def run(tag,label):
    preflight();bind8();p=Probe('g3');ok=[];failed=[]
    v,=[v for v in read(L/'combat-solve-6/run01/lead.gz')['arms']if v['source']=='potion'and v['name']=='Rampage']
    try:
        with worker8(tag)as u:
            for mode in range(3):
                for lv in (0,1):
                    for n in (1,2,5):
                        for remove in ([],[9,8,7,6]):
                            x=copy.deepcopy(v['inp']);r=x['control'];r.update(enc='MAWLER_NORMAL',remove=remove,add=[['Rampage',lv]]*n)
                            if mode==2:r.update(potions=['SwiftPotion',ATT],relics=['BagOfPreparation'])
                            try:ok.append(attempt(p,u,x,v,mode))
                            except Exception as e:
                                d=e.__traceback__.tb_next.tb_frame.f_locals
                                failed.append(dict(x=x,mode=mode,error=traceback.format_exc()[-1800:],**{k:d[k]for k in ('tape','classes','f','nf','offers','a')if k in d}))
                                if u.p.poll()is not None:u.__init__(tag)
    finally:p.close()
    print(len(ok),len(failed),Counter(v['offers'][0]for v in ok),Counter(max(len(z[2])for z in v['classes']) for v in ok))
    save('fixture/'+label+'.gz',dict(tag=tag,ok=ok,failed=failed))
if __name__=='__main__':run(*sys.argv[1:])
