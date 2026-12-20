"""Descriptive opportunity and opening checks. No selection or policy changes."""
from base import *
from statistics_diag import intervals,avg
def drift():
    eggs={'Attack':'MoltenEgg','Skill':'ToxicEgg','Power':'FrozenEgg'}
    by=Counter();selected=Counter();affected=set();counts=Counter();details=[]
    ds=Counter();ss=Counter()
    for f in sorted((W/'plans/principal').glob('G*.gz')):
        x=load(f);r=x['r']
        if r['horizon']=='fixed' and r['requested']!=r['h']:ss[r['stage']]+=1
        for pair,d in zip(x['pairs'],r['suffix']):
            source=load(W/'public'/d['path'])
            diff=d['t']-r['start']['t']
            ds[round(diff,5)]+=1
            for tag in 'AB':
                for j,mm in enumerate(pair[tag]['moves']):
                    y=source['menus'][d['anchor']+j+1]
                    counts['opportunities']+=1
                    for i in mm['drift']:
                        c=mm['cards'][i];old=y['historical'][i]
                        assert c['kind']==old['kind'] and c['enchantments']==old['enchantments']
                        name=eggs[c['card_type']]
                        assert c['level']==old['level']+1 and any(k==name and on for k,_,on in r['public']['native_counters'])
                        by[name]+=1
                        selected[name]+=int(mm['pick']==i)
                        affected.add(r['id'])
                        details.append([r['id'],d['seed'],tag,j,i,name,c['kind'],mm['pick']==i])
    return dict(all=by,selected=selected,affected=sorted(affected),moves=counts,anchor_delta={str(k):v for k,v in ds.items()},
                shortened=ss,details=details)
def sensitivity(v):
    data=v['G']
    end_lengths=defaultdict(list)
    for x in data:
        if not x['complete']:continue
        for c in x['rows']:
            length=x['suffix'][c['m']]['h']
            aa,bb=[c['cells'][k] for k in 'AB']
            vec=dict(A=aa['net'],B=bb['net'],D=aa['net']-bb['net'],A_win=int(aa['win']),B_win=int(bb['win']))
            if x['horizon']=='end':end_lengths[x['stage']+'/'+str(length)].append(vec)
    # Descriptive cell means only. Within end-window lengths do not assign equal world weights.
    return {k:dict(pairs=len(a),**{field:avg(x[field] for x in a) for field in a[0]}) for k,a in end_lengths.items()}
def historical(v):
    by=[];group=[]
    for x in v['B']:
        if not x['complete']:continue
        vals={}
        for side in 'LP':
            for proto in 'NR':
                for field,scale in [('loss',1),('win',100)]:
                    old=x['scores'][side][proto+'_'+field]*scale
                    new=x['pred'][proto+'_'+side][field]*scale
                    tag=proto+'_'+field
                    vals[side+'_old_'+tag]=old
                    vals[side+'_shift_'+tag]=new-old
            row=x['original'][side]
            vals[side+'_opening_shift']=row['opening']-row['hp']
            vals[side+'_changed']=int(row['opening']!=row['hp'])
        for k in list(vals):
            if k.startswith('L_'):vals['P-L_'+k[2:]]=vals['P_'+k[2:]]-vals[k]
        by.append(vals)
        group.append(x['boss'])
    return intervals(by,group,load(RES/'design.json')['eligible'])
def main():
    v=load(RES/'observations.gz')
    z=dict(drift=drift(),opening=historical(v),end_by_length=sensitivity(v))
    path=RES/'supplement.gz'
    if path.exists():assert load(path)==z
    else:save(path,z)
    print(z['drift']['all'],z['drift']['selected'],z['drift']['shortened'])
if __name__=='__main__':main()
