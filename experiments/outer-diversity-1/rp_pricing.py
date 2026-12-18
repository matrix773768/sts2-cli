"""A visible relic can be melted. Detect ambiguous rebates using native button support; no use of future payouts."""
from diversity import *
from concurrent.futures import ProcessPoolExecutor
import gc
def setup():gc.disable()
def scan(ref):
    data=load(ref);raw=load(data['ref']);cases=[];counts=Counter()
    for g,uid in zip(raw['rows'],data['ids']):
        seen=set()
        for q in g.get('outside',[]):
            if not q.get('shop') or (q['act'],q['floor']) in seen:continue
            seen.add((q['act'],q['floor']))
            goods=q['shop']['cards']
            if not goods:continue
            counts['nonempty']+=1
            rel=dict(q['relics'])
            courier='TheCourier' in rel;member='MembershipCard' in rel
            if not (member or courier):continue
            counts['discount_screens']+=1
            waxing='ToyBox' in rel
            if not waxing:continue
            counts['toy_box']+=1
            poss=[]
            for co in range(int(courier)+1):
                for me in range(int(member)+1):
                    prices=[p*(4 if co else 1)//((5 if co else 1)*(2 if me else 1)) for _,p,_ in goods]
                    if all((v<=q['gold'] and goods[j][0]!=None and goods[j][1]<999999)==(f'ShopBuyCard {{ idx: {j} }}' in q['menu']) for j,v in enumerate(prices)):
                        poss.append(prices)
            # Use only pre-purchase masks for the menu. Actual debit is a separate diagnostic.
            cases.append(dict(id=uid,t=q['i'],floor=q['floor'],gold=q['gold'],offers=poss,base=[p for _,p,_ in goods],
                     paid=q['gold']-q['after'][2],button=q['menu'][q['raw']]))
    return counts,cases
def main():
    safe();total=Counter();out=[]
    with ProcessPoolExecutor(4,initializer=setup) as p:
        for c,rows in p.map(scan,read(Z/'sources.json')['parts']):total.update(c);out.extend(rows)
    print(total,Counter(len(r['offers']) for r in out),flush=True)
    print(dump(Z/'pricing.json',dict(stats=total,checks=out)))
if __name__=='__main__':main()
