from common import *
import records,host
def run(tag,lane,n='1'):
    path=T/'smoke'/tag
    host.prepare(path,lane)
    tasks=host.order(lane,True,int(n))
    host.boot(path)
    for task in tasks:
        for mode in host.MODES[:3]:
            d=path/mode
            r=records.produce((d,task,mode,'smoke',False))
            v=records.open_record(d,r['ref'],task,mode,'smoke')
            if mode==host.OLD:x=v
            else:records.compare(x,v)
            print(now(),r['units'],mode,round(r['cost']['worker'],3),r['risks'][:2])
