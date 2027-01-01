from develop7 import *
def fixed():
    group=panel('dev')
    for title,keys in [('hard',('1Elite','1Boss','2Elite','2Boss')),('boss',('1Boss','2Boss')),('late',('2Elite','2Boss')),('second',('2Boss',))]:
        pack(title,[r for r,b in group if r['cell']in keys])
    a=load_labels('standard,extend')
    out=[]
    for m,rows in a.items():
        for c in CELLS:
            y=[v['r']for v in rows if v['r']['cell']==c]
            out.append(dict(mode=m,cell=c,n=len(y),hp=sum(v['hp']for v in y),wins=sum(v['win']for v in y),
                seconds=sum(x['ns']for x in y)/1e9,switches=sum(t.get('switch',0)for t in y),cap=sum(i.get('timeout',0)for i in y)))
    table('DEV_START',out)
    stamp('PHASE2_DEV',dict(fast='Push',decision='Carry Push. Additional cheap continuation generates credible signal. Address late deaths and test fixed pairs before lock.',
      group='472 development entrances. Eight cells. 226 hard. No held result, clocks exploratory under concurrent dev jobs.',
      variants=['Reuse (dedup)','Half (2 worlds)','Thin (drop legacy)','Fight (terminal rollouts)','Round (second C)','Prior (shrink)','Push (shortlist + shrink)','Hunt (limit by quote)','Dual (confirmation)'],
      scope='PriceA 32 is a subset of dev. Frozen screening evidence only. C0/T and Fast experiments not simultaneous timing.',
      issue='Batch-size rounding changed a tied choice w0771Boss at step zero in Reuse. No settlement change there. Preserve F6 as separate path.'),
      [H/'jobs/rolloutTwin.json',H/'matches/standard/order.json',H/'jobs/extend0.json',H/'perf/standard.gz',H/'perf/extend.gz',H/'pilotPairs.json',D/'DEV_START.csv'],
      modules=['tactical7.py','dash7.py','develop7.py','twin7.py','start7.py','pairs7.py'])
if __name__=='__main__':fixed()
