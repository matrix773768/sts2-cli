from arena_f9 import *
def freeze():
    verify('PAIRS');base=verify('BASE')
    slots=get(G/'confirm.gz')
    assert len(slots)==154 and sorted(set(r['donor'] for r,b in slots))==base['held']
    assert all(r['i']!=125 for r,b in slots)
    assert not set(base['held'])&set(base['fixed']+base['lab'])
    log(H/'confirm.gz',slots)
    costs={}
    for tag in ('warm2','timing'):
        orders=get(H/'matches'/tag/'order.json')
        costs[tag]={k:sum(q[5][2] for q in orders['order']if q[2]==k) for k in orders['arms']}
    assert get(H/'preproof0.json')['stats']['tamper']==12
    pin('FINAL',dict(primary='Both',arms=MODES,cfg={k:cfg(k) for k in MODES[2:]},threshold='F8: 0.85 original margin + 0.15 bounded +/-5 raw resource margin, round(6)>0.25, no new candidates, 6000 nodes per request, first two worlds',
        pilot=costs,calibration='F8 extra 1 and add4 both low; extrapolate between +8 and +12 to +10. Lock before play. No retrospective retiming on winners.',
        clock='Rotated six arms then exact reverse. Pairwise max<=20 P, any single breach reported. Add10 total ratio <=10% required. Controller plus requests through settlement.',
        measure='51 historical donors. Cell mean after donor averages. 20000 paired donor draws 880224 shared across cells, percentile CI. deaths zero. Tech unresolved no imputation. Descriptive. No promotion. Require HP gains supported over Plan, Joint and matched Add10 before independent improvement. Also disclose F8 +1 HP T challenge.',
        split=Counter(r['cell'] for r,b in slots)),[E/k for k in ('arena_f9.py','final_f9.py','cold_f9.py','menu_f9.py','windows_f9.py','equiv9.py','resume9.py','pilot9.py')]+
        [D/'RANK.json',D/'PAIRS.json',D/'FACTOR.json',D/'WINDOW.csv',H/'confirm.gz',H/'preproof0.json',H/'build/f8/f5.exe',H/'matches/timing/order.json',H/'matches/warm2/order.json'])
    print(costs)
if __name__=='__main__':freeze()
