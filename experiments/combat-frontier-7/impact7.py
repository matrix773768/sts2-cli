"""A direct estimate of the first commitment effect. A fight contributes at most once.
Do not select by HP or by win. On-policy autonomous outcomes remain a separate endpoint."""
from hub7 import *
import pairs7
from math import sqrt
BASE_ARM='Pack_384_control_U_0_0_6'
ALT_ARM='G_full_mix_2_3_0'
def measure(label,m):
    w=get(W/label/m[0]/(m[1]+'.gz'))['result']['world']
    return w
def select():
    refs=[];details=[];affected=Counter()
    for num,(r,b)in enumerate(panel('hard')):
        name=r['id']
        a=measure('size0',(BASE_ARM,name))
        v=measure('mix0',(ALT_ARM,name))
        for la,lv in zip(a['search_log'],v['search_log']):
            u,z=la['f6'],lv['f6']
            assert la['step']==lv['step'] and u.get('offer',{}).get('words')==z.get('offer',{}).get('words')
            if u['commit']==z['commit']:continue
            j=la['step'];hold=u['pick'];new=z['pick']
            roll=z['result7'];orig=u['result7'];t=roll['steps']
            assert t[:2]==orig['steps']and len(t)==4
            assert orig['pick']==roll['base'] and roll['reason']=='contest'
            assert a['tape'][:j]==v['tape'][:j]
            marginOnly=new!=0 and roll['values'][new]-roll['values'][0]<=1
            row=dict(id=name,j=j,cell=r['cell'],donor=r['donor'],prefix=a['tape'][:j],turn=la['turn'],
                     index=len(refs),words=[u['commit'],z['commit']],scope='first',
                     tags=[x['offer']['kinds'][x['pick']]for x in (u,z)],margin=marginOnly)
            refs.append(row)
            def delta(x):
                s=dict(zip(x['job']['indices'],x['values'],strict=True));return s[new]-s[hold]
            details.append(dict(id=name,idx=row['index'],j=j,turn=la['turn'],anchor=int(hold==0),revert=int(new==0),
                initial=roll['initial'],before=hold,after=new,first=z['offer']['kinds'][new],
                size=len(z['offer']['words']),shortlist='.'.join(map(str,roll['focus'])),windows=len(roll['windows']),
                priced=roll['prior'][new]-roll['prior'][hold],updated=roll['values'][new]-roll['values'][hold],
                C=delta(t[0]),combo=delta(t[1]),fresh=delta(t[2]),third=delta(t[3]),threshold=marginOnly))
            affected[r['cell']]+=1
            break
        else:assert a['tape']==v['tape']
        if num%40==0:pulse('cohort')
    print(len(refs),affected)
    log(H/'combatPairs.json',dict(group='hard',rows=refs))
    log(H/'offerImpact.json',details)
    stamp('PHASE4A',dict(question='Does confirmation with independent terminal and third-boundary evidence improve the first changed word?',
        base=BASE_ARM,variant=ALT_ARM,reference='same continuation as Fast-384. Family 55, 48 fresh paired worlds. No filtering by payment.',
        scope='all first word changes in the 226 development fights. Decision quality at shared prefix, not autonomous performance.'),
        [H/'combatPairs.json',H/'offerImpact.json',H/'perf/mix0.gz',H/'perf/size0.gz',H/'build/quick1/pin.json',H/'clean/cold7/pin.json',
         H/'jobs/checkvaryingPrice.json',D/'VOLATILE.csv',D/'MIX_TEST.csv',D/'CROSS.csv',D/'WIRE.csv',D/'RETURN.csv'],
        modules=['back7.py','concord7.py','impact7.py','balance7.py','wire7.py','speed7.py','public7.py','mileage7.py','hurdle7.py','error7.py'])
def run():
    original=pairs7.load('combatPairs')
    todo=[t for t in original if not (W/'marginal'/('%04d.gz'%t[0]['index'])).is_file()]
    print('pending',len(todo),flush=True)
    if not todo:return
    rows=todo[:12]
    def record(path,data):
        if path.parent==H/'jobs':path=path.with_name('marginal_from_'+str(rows[0][0]['index'])+'.json')
        log(path,data)
    pairs7.log=record
    pairs7.load=lambda _:rows
    pairs7.batch('marginal','quick1','combatPairs',BASE_ARM,55,48)
def check():
    q=get(H/'combatPairs.json')['rows'];details=get(H/'offerImpact.json')
    assert len(q)==len(set(x['id']for x in q))
    ref=get(H/'jobs/checkmarginal.json')['states']
    assert ref['samples']==96*len(q)
    hp={m:{r['r']['id']:r['r']['hp']for r in get(H/'perf'/(l+'.gz'))[m]}for l,m in [('size0',BASE_ARM),('mix0',ALT_ARM)]}
    out=[]
    for x,t in zip(q,details,strict=True):
        i=x['index']
        y=get(W/'marginal'/f'{i:04}.gz')
        assert y['o']==x and y['mode']==BASE_ARM and len(y['samples'])==48 and y['cfg'][1]==55
        v=[b['hp']-a['hp']for a,b in y['samples']]
        m=st.fmean(v);s=st.stdev(v)/sqrt(len(v))
        name=x['id']
        out.append(dict(t,cell=x['cell'],priorTag=x['tags'][0],priorWord='.'.join(map(str,x['words'][0])),
             newWord='.'.join(map(str,x['words'][1])),delta=m,se=s,positive=int(m>1.96*s+1.e-6),
             negative=int(m< -1.96*s-1.e-6),beforeHP=hp[BASE_ARM][name],afterHP=hp[ALT_ARM][name],
             realized=hp[ALT_ARM][name]-hp[BASE_ARM][name]))
    table('MARGINAL',out)
    for rows in (out,[r for r in out if r['threshold']],[r for r in out if not r['threshold']]):
        if not rows:continue
        print(len(rows),round(st.fmean(x['delta']for x in rows),4),sum(x['positive']for x in rows),sum(x['negative']for x in rows),
              sum(x['realized']for x in rows))
if __name__=='__main__':dict(select=select,run=run,check=check)[sys.argv[1]]()
