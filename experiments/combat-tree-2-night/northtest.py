"""Post-lock tests on original failures only. Never modify the forward results."""
from north2 import *
from collections import Counter
import traceback
AFFECTED='35_6 38_4 39_6 40_5 42_5'.split()
def diagnose(arm='Tree',tag='v35',keys=','.join(AFFECTED),enter=gate26):
    w=projector();fam=fresh(NAT)
    with observe(tag)as u:
        for k in keys.split(','):
            assert k not in get('north/lock.json')['quarantine']
            v=get(f'north/{k}-{arm}.gz');path=v['steps'];t=path[-1]
            g=enter(fam[k]['frame']|v['facts']);s=tuple(t['s']);a=t['a']
            b=t['frame']['board']
            print(k,a,'turn',t['turn'],'debit',t['frame']['paid'],'player',b['hp'],b['powers'])
            print('foes',[(e['hp'],e['attack'],e['powers'])for e in b['enemies']])
            old=path[-2]['frame']['board']
            print('before',[(e['hp'],e['attack'],e['powers'])for e in old['enemies']],old['powers'])
            if g.enemy==201:print('held',[(x['kind'],x['cost'])for x in old['hand']],'end',[(x['kind'],x['cost'])for x in b['hand']])
            fee,_,_,den,steps=u.step(g,s,a)
            print('step',fee,den,len(steps))
            hits=0
            for n,y in steps:
                if s[79]==1 and not y[27]and y[79]==2:
                    print('auto',n,y[:6],y[15],y[378],y[123])
                    if y[3] == 0:continue
                    f,_,_,d,ys=u.step(g,y,0)
                else:f,d,ys=0,1,[(1,y)]
                for q,z in ys:
                    if ([0,z[3],z[4],z[5],z[60]] if g.enemy==128 and len(b['enemies'])==5 else [z[3],z[4],z[5],z[60],z[236]])[:len(b['enemies'])]!=[e['hp']for e in b['enemies']]:
                        if len(steps)==len(ys)==1:print('unmatched',z[3:6],z[123],[(j-3,z[j])for j in range(3,387)if z[j]!=s[j]])
                        continue
                    hits+=1
                    if hits>1:continue
                    print('fields',z[123],[(j-3,z[j])for j in range(3,387)if z[j]!=s[j]],'bills',fee,f,z[138])
                    try:w.project8(g,z,b);print('MATCH')
                    except Exception as e:
                        print([(Path(u.filename).stem,u.lineno,u.line[:100]) for u in traceback.extract_tb(e.__traceback__)[-2:]],str(e)[:160])
            print('count',hits)
if __name__=='__main__':diagnose(*sys.argv[1:])
