"""Historical development only. No newly simulated actions or ranking by eventual return."""
from nbase import *
from ncp import csvtext
from statistics import fmean
import brotli,math
f=R/'docs/combat-deep-1'
limits=[1,2,4,8,16]
variants=['P','D1']+['m'+str(m)for m in limits]+['Sync']
def loadcell(i):
    d=DEEP/'runs'/('root'if i<384 else'more');j=i if i<384 else i-384
    book=d/f'index/{j}.gz'
    ref=read(book)['arms']['matrix']['artifact']
    art=d/ref['path']
    assert d in art.resolve().parents
    blob=art.read_bytes()
    assert sha(blob)==ref['hash'] and len(blob)==ref['size']
    return orjson.loads(brotli.decompress(blob))['x'],[fh(book),ref['hash']]
def packed(q):
    arms=q['chosen']
    keyed=defaultdict(dict);refs={}
    for k,names,r in q['data']:
        assert len({arms[a]for a in names})==1
        assert bool(r[0])==bool(r[1])and 0<=k<8
        for arm in names:
            assert k not in keyed[arm]
            keyed[arm][k]=r[:3]
    assert set(arms)==set(keyed)
    for a,j in arms.items():
        assert set(keyed[a])==set(range(8))
        if j in refs:assert refs[j]==keyed[a]
        refs[j]=keyed[a]
    return keyed
def compute():
    guard();src=read(f/'paired.gz')['value'];prior=read(f/'deep-exclude.gz')
    assert len(src)==670 and len({v['ancestor']for v in src})==384
    assert all(q['status']=='ok'and not q['fallback']for q in src)
    proof=[];rows=[];checks=Counter()
    for i,v in enumerate(src):
        assert i==v['i']
        x,ref=loadcell(i);proof.append(ref)
        assert x['choice']==v['chosen']and not x['stop']
        c=x['choice'];g=x['book'];m=v['M'];order=g['order'];must=g['must']
        assert len(order)==len(g['pool'])==m and len(set(order))==m
        assert c['P']==g['parent'] and c['P']in must
        assert not(set(must)-set(order))
        assert len(x['rows'])==v['K']==(m*8 if m>1 else 0)
        assert order.index(c['Sync'])+1==v['rank']
        cells={(a['j'],a['h']):a for a in x['rows']}
        if m>1:
            assert set(cells)=={(j,h)for j in order for h in range(8)}
            for k,a in enumerate(('D1','Sync')):
                rank=x['rankings'][a]
                assert rank['j']==c[a]
                for j,z in rank['values']:
                    assert math.isclose(z,fmean(cells[j,h]['score'][k]for h in range(8)),abs_tol=1e-6)
        waves=packed(v)
        for arm in variants:
            take=(set(must+order[:int(arm[1:])])if arm[0]=='m'else {c['P']}if arm=='P'else set(order))
            assert c[arm]in take
            paid=[]if arm in ('P','D1') else [w for (j,h),w in cells.items()if j in take]
            hz=[waves[arm][h]for h in range(8)]
            def score(against,slot):return fmean(y[slot]-waves[against][h][slot]for h,y in enumerate(hz))
            rows.append(dict(i=i,ancestor=v['ancestor'],act=v['act'],room=v['room'],enc=v['enc'],arm=arm,
                count=len(take),pool=m,mandatory=len(must),have=int(c['Sync']in take),match=int(c['Sync']==c[arm]),
                changed=int(c[arm]!=c['D1']),d1=score('D1',0),full=score('Sync',0),parent=score('P',0),
                win=score('D1',1),used=score('D1',2),cells=len(paid),
                measured_s=None if arm=='D1'else sum(u['elapsed']+u.get('leaf_s',0)for u in paid),
                nominal_moves=None if arm=='D1'else sum(u['charge'].get('moves',0)for u in paid),
                terminal=sum(u['status']=='Certified'for u in paid),decision=c[arm]))
        checks.update(roots=1,cells=len(cells),one=m==1,keys=len(v['data']),proof=v['winProof'])
        if not i%192:print(now(),i,checks,flush=True)
    summary=[]
    for a in variants:
        view=[q for q in rows if q['arm']==a]
        bins=defaultdict(list)
        for z in view:bins[z['ancestor']].append(z)
        def bonded(k):return fmean(fmean(t[k]for t in b)for b in bins.values())
        def avg(k):return fmean(t[k]for t in view)
        summary.append(dict(arm=a,roots=len(view),donors=len(bins),conditions_per_choice=8,
            candidates=avg('count'),include=sum(u['have']for u in view),match=sum(u['match']for u in view),
            changes=sum(u['changed']for u in view),cells=sum(u['cells']for u in view),
            wall_ms=None if a=='D1'else avg('measured_s')*1e3,moves=None if a=='D1'else avg('nominal_moves'),
            hp_d1_world=bonded('d1'),hp_d1_root=avg('d1'),hp_sync_world=bonded('full'),
            hp_p_world=bonded('parent'),win_d1_world=bonded('win'),used_d1_world=bonded('used')))
    dest=T/'deeper'
    ph=put(dest/'old.gz',dict(inputs=proof,rows=rows))
    t=put(D/'DEEP-HISTORICAL.csv',csvtext(summary))
    put(D/'DEEP-HISTORICAL.json',dict(matrix=ph,script=fh(Path(__file__)),checks=checks,table=t,
        old=fh(f/'paired.gz'),excluded=fh(f/'deep-exclude.gz'),previous=len(prior['rows']),
        meaning='historical only. mandatory union first m in frozen public order, paid all eight per admitted option. Retained wall seconds in archived cell and leaf clocks, sum without setup. No D1 cost inferred from D2. No change to any historical record.'))
    print(checks,[(a['arm'],a['include'],a['match'],round(a['hp_d1_world'],4),a['wall_ms'])for a in summary])
if __name__=='__main__':compute()
