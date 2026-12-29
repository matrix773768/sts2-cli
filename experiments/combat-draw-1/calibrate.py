from probe import *
import probe
import lab
def variants():
    return [('archive',0,58000),('control',0,58000),('card_direct',260,58000),
       ('pages',768,58000),('shared',769,58000),('combo',835,58000),
       ('suffix',1859,58000),('wide',769,108000),('comboWide',835,108000)]
def observe(r,y,arm,mode,tick,j,c):
    s=y['s'];w=s['work'];n=s['reuse'][0] if 'reuse'in s else [0]*32
    return dict(key=r['key'],stage=r['stage'],cell=r['cell'],donor=r['donor'],arm=arm,mode=mode,tick=tick,rank=j,**c,
        logical=w['fuel'],nodes=s['nodes'],menus=w['menus'],net=w['net'],rule_ns=w['rule_ns'],net_ns=w['net_ns'],menu_ns=w['menu_ns'],
        extra=n[28],asked=n[27],card=n[0],cached=n[1],crossnode=n[2],crosslane=n[3],visits=n[23],public_cached=n[24],
        invalidated=n[25],eligible=n[5],templates=n[7],paths=n[13],dup=n[14],
        rootlen=len(s['prices']),chosen=s['win'],first=y['a'],action='.'.join(map(str,s['prices'][s['win']][0])),
        d1=s['mass'][0][0],d2=s['mass'][0][1],d3=s['mass'][0][2],cross=s['mass'][0][7],residual=s['mass'][0][10])
def stress2(tag):
    region=dict(vars(probe),allm=835)
    names.extend(['public','public_hit','refresh','projection','ask_suffix','new_suffix'])
    types.FunctionType(stress.__code__,region)(tag)
def totals(v):
    return {a:round(mean(z['ns'] for z in v if z['arm']==a)/1e6,3)for a in sorted(set(z['arm']for z in v))}
def speed2(tag,rep):
    verify()
    full=[]
    with closing(Host(tag))as h,closing(Host('a4'))as a:
        tasks=list(roots('pilot'))
        for arm,mode,cap in variants():timed(a if arm=='archive'else h,tasks[0][1],mode,cap)
        for t in range(rep):
            for i,(r,q) in enumerate(tasks):
                stamp=f"{tag}/curve/{t}-{r['key']}.gz"
                if (OUT/stamp).exists():full+=get(stamp);continue
                b=get('probe/'+r['key']+'.gz')
                order=variants()
                random.Random(8243+i).shuffle(order)
                if t%2:order.reverse()
                records=[]
                for j,(arm,mode,cap)in enumerate(order):
                    y,timing=timed(a if arm=='archive'else h,q,mode,cap)
                    if cap==58000 and arm!='suffix':check(y,b,r['key'])
                    records.append(observe(r,y,arm,mode,t,j,timing))
                save(stamp,orjson.dumps(records));full+=records
                if i%32==31:info('calibration',t,i+1,totals(full))
    export(tag.upper()+'_CURVE.csv',full)
if __name__=='__main__':
    if sys.argv[1]=='test':stress2(sys.argv[2])
    else:speed2(sys.argv[2],int(sys.argv[3]))
