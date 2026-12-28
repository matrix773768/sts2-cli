"""Public rule probes on dev openings. Multiple observations of an entry do not count as new entries."""
from morecards import *

def use(label,tag,kind,arm):
    w=details.install()
    c=Counter()
    from life8 import Life
    p=Life()
    try:
        with observe(label)as u,service(label)as h:
            for r in manifest(['card.'+kind]):
                k=r['rank'];fn=OUT/tag/(k+'-'+arm+'.gz')
                if fn.exists()or not get('vis3/'+k+'-D0.gz')['ok']:continue
                v=dict(key=k,arm=arm,build=label,limit=600,ok=False,control=kind)
                def bind(f):
                    nonlocal_g.append(enter(f))
                    return nonlocal_g[-1]
                nonlocal_g=[]
                def test(h,hand,s,arm,limit):
                    g=nonlocal_g[-1]
                    opts=u.menu(g,s)
                    if not s[27]:
                        a=next((a for a in opts if 0<a<=64 and w.math5.KINDS[g.data[(a-1)//4][0]]==kind),None)
                        if a:
                            cost,_,_,_,out=u.step(g,s,a)
                            assert cost==0 and len(out)==1
                            return {'D':[[{'length':1,'word':a,'fee':cost}.get(q,0)for q in NF]],'F':[]}
                    return quote(h,hand,s,'D0',limit)
                try:tested(r,p,h,u,arm,600,v,test,bind)
                except (AssertionError,ValueError,KeyError,OverflowError,RuntimeError,IndexError,TypeError)as e:
                    v['error']=exc(e);v['trace']=traceback.format_exc()[-1100:]
                save(fn,v)
                flags,cards=detail(r,v)
                c['n']+=1;c['ok']+=v['ok'];c['active']+=cards[kind]>0;c['turned']+=cards[kind];c.update(flags)
                if not v['ok']:print(k,v['error'])
    finally:p.close()
    print(arm,c)
def report(tag):
    rows=[]
    for f in sorted((OUT/tag).glob('*.gz')):
        v=get(f)
        r=get('newdom/'+v['key']+'.gz')
        rows.append(row(r,v,'forced-dev',v['control']))
    table('CONTROLS.csv',rows)
    print(tally(rows,['kind']))
if __name__=='__main__':
    if sys.argv[1]=='report':report(sys.argv[2])
    else:use(*sys.argv[1:])
