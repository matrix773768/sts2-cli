"""Human-readable, offline inspection of a verified frozen entry. No model loads.
Usage: python -B trace7.py w1252Boss Plan,T 24 10"""
import csv,json,gzip,sys,re
from pathlib import Path
base=Path(__file__).resolve().parents[2]
docs=base/'docs/combat-frontier-7'
root=base.parent/'combat-frontier-7'
def read(p):
    with gzip.open(p,'rt',encoding='utf8')as f:return json.load(f)
def compact(d,b):
    played=re.search(r'hand_idx: (\d+)',d)
    if played:
        t=b['hand'][int(played[1])]
        return f"{t['kind']}{'+'*t['level']}@{t['cost']} {d}"
    return d
def num(x):
    return '·'if x is None else str(round(x,4))
def inspect(key,arm,j,n):
    assert arm in json.loads((docs/'FROZEN.json').read_bytes())['plan']['arms']
    with (docs/f'FIGHT_{arm}.csv').open(encoding='utf-8-sig')as f:
        row,=[r for r in csv.DictReader(f)if r['id']==key]
    assert re.fullmatch(r'w[0-9]+(Weak|Normal|Elite|Boss)',key)and row['status']=='verified'
    proof=read(root/'nativeFinal'/row['proof']/(key+'.gz'))
    z=read(root/'final'/arm/(key+'.gz'))
    x=z['control']if 'control'in z else z['result']['world']
    tape=x['tape'];q=proof['native'];frames=proof['frames']
    assert q['tape']==tape and q['settled']==int(row['hp'])
    print(key,arm,row['enc'],'final',q['settled'],'drank',q['drink'],'paid',q['paid'],'moves',len(tape))
    if j<0:j=max(0,len(tape)+j)
    assert j>=0 and n>0
    if j>=len(tape):return
    if 'search_log'in x:
        k=max(l['step']for l in x['search_log']if l['step']<=j)
        for l in x['search_log']:
            if l['step']<k or l['step']>=j+n:continue
            u=l.get('f6',l['f5'])
            y=u.get('result7',{})
            o=u.get('offer',{})
            print('root',l['step'],'turn',l['turn'],'trials',l['stats']['steps'],'complete',len(l['options']),
                  'reason',y.get('reason'),'first',y.get('initial'),'base',y.get('base'),'slate',y.get('focus'),
                  'pick',u.get('pick'),'command',u['commit'])
            if not y.get('steps'):continue
            prices=[dict(zip(s['job']['indices'],s['values']))for s in y['steps']]
            print('    sample counts',*[len(s['job']['keys'])for s in y['steps']])
            for i,w in enumerate(o['words']):
                values=y.get('values')
                f=y.get('windows',{}).get(str(i),[])
                rate=y.get('priority',{}).get(str(i),[])
                print('   ',i,o['kinds'][i],w,'by stage',*[num(p.get(i))for p in prices],
                      'after',num(values[i])if values else '-','priority',num(rate[4])if rate else '-',
                      'projected cost',num(f[1]['loss'])if f else '-')
    for i in range(j,min(len(tape),j+n)):
        frame=frames[i];v=frame['board']
        action=frame['detail'][tape[i]]
        assert action==q['proof']['binding']['actions'][i]
        print('step',i,'turn',v['turn'],'hp/block/energy',v['hp'],v['block'],v['energy'],
              'enemies',[(e['hp'],e['block'],e['intent'],e.get('attack'))for e in v['enemies']],
              'top',[t['kind']for t in v.get('top',[])],'slot',tape[i],compact(action,v))
def main(key,arms='Plan,Fast,T',j='0',n='1'):
    for m in arms.split(','):inspect(key,m,int(j),int(n))
if __name__=='__main__':main(*sys.argv[1:])
