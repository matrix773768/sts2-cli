from common import *
import host
def run(tag,lane):
    path=T/'probe'/tag
    host.prepare(path,lane)
    task=host.order(lane,True,1)[0]
    a=host.donor(task)
    b=host.poentry.encounter(a,2) if a else None
    print(task,now());host.boot(path)
    for mode in (host.OLD,'TRAIN','FULL'):
        host.tick()
        host.capture=[] if mode==host.OLD else None
        x=host.generate(task['seed'],b,mode)
        put(path/(mode+'.gz'),x)
        if host.capture:
            put(path/'raw.gz',host.capture)
            for role,js,ys in host.capture:
                r=host.proof('meter' if role=='paired' else role,js)
                print(role,len(js),sig(r)==sig(ys),list(js[0]))
        if mode=='TRAIN':
            tr,=host.proof('train',[host.request(x,b)])
            put(path/'tr.gz',tr)
        print(now(),mode,x['status'],dict(host.cost))
