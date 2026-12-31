"""Independent end-turn and instance audits. All historical coordinates offline only."""
from swap_f6 import *
import re
def cards(b):return [c['kind']for c in b['hand']]
def active(b):return [(e['kind'],e['hp'],e['attack'])for e in b['enemies']if e['hp']>0]
def code(u):return '.'.join(map(str,u))
def facts(name):
    guard(True);setup()
    allrows=[];samples=[];freeze={}
    with closing(pv.g.Probe('g3'))as g:
        def sim(z,actions):
            return g(**pv.hdr(z['b']),actions=actions,init=True)
        for key in ('w1401Boss-7','w1401Boss-13','w0912Boss-12','w1412Boss-29','w1721Boss','w0642Elite','act-None','draw-None'):
            z=get(W/f'inspect/{key}.gz')
            head=z['offline']['audit_force']
            l=z['result']['world']['search_log'][0]
            f=l['f6'];o=f['offer']
            for i,word in enumerate(o['words']):
                frames=sim(z,head+word);post=frames[-1].get('board')
                last=frames[-2]['board']
                traces=f['traces'][i]
                for t in traces:
                    assert t['played'][:len(word)]==word
                    for m,part in enumerate(t['trace'][:len(word)]):
                        x=frames[len(head)+m]
                        assert part['binding']['action']==x['detail'][word[m]]
                        assert [c[0]for c in part['pre']['hand']]==cards(x['board'])
                u=traces[0];bound=u['bound']
                acts=[v['binding']['card']or v['binding']['kind']for v in u['trace'][:len(word)]]
                samples.append(dict(case=key,k=i,word=code(word),kind=o['kinds'][i],acts='+'.join(acts),
                    hp0=last['hp'],block=last['block'],energy0=last['energy'],incoming=str(active(last)),card0='+'.join(cards(last)),
                    hp1=post['hp']if post else frames[-1]['settled'],energy1=post['energy']if post else None,card1='+'.join(cards(post))if post else '',
                    nextMenu=len(frames[-1].get('detail',[])),boundHP=bound and bound['hp'],score=f['price']['values'][i],
                    samples=len(traces),terminalDeaths=f['price']['risk'][i],nominee=f['shadow']if 'shadow'in f else f['pick'],physical=code(f['commit'])))
                freeze[(key,i)]=frames
        for item in csv.DictReader((FD/'PROPOSALS.csv').open(encoding='utf-8-sig')):
            if not int(item['paidAtEnd']):continue
            id=item['id'];j=int(item['j']);v=get(ROOT/item['group']/f'c/{id}.gz')
            seq=v['result']['world']['tape'][:j]+list(map(int,item['path'].split('.')))
            frames=sim(v,seq)
            assert sig(frames[j:])==item['frame']
            b=frames[-2]['board'];end=frames[-1];initial=b['hp']
            assert frames[-2]['detail'][seq[-1]]=='EndTurn'
            attack=sum(d*n for _,_,a in active(b)if a for d,n in [a])
            assert attack<=b['block']
            kinds=[]
            for t,i in enumerate(seq[:-1]):
                match=re.match(r'PlayCard \{ hand_idx: (\d+)',frames[t]['detail'][i])
                if match:
                    c=frames[t]['board']['hand'][int(match[1])]
                    if c['kind']=='InfernoCard':kinds.append(c['level'])
            beckon=cards(b).count('Beckon')
            counter=len(kinds)
            assert sum(6+3*q for q in kinds)==dict(b['powers']).get('Inferno',0)
            x=initial-6*beckon
            assert end['paid']==[[initial,initial-6*beckon-counter]]
            actual=end['board']['hp']if 'board'in end else end['settled']
            assert actual==x-counter
            allrows.append(dict(id=id,j=j,k=item['k'],path=item['path'],attack=attack,block=b['block'],hp=initial,
                beckon=beckon,cExpected=x,counter=counter,after=actual,menu=len(end.get('detail',[])),proof=item['frame']))
        assert len(allrows)==63
        for key,values in [('w1401Boss-7',(74,74)),('w1401Boss-13',(68,68)),('w0912Boss-12',(40,39)),('w1412Boss-29',(2,0))]:
            l=get(W/f'inspect/{key}.gz')['result']['world']['search_log'][0]['f6']
            for r in l['price']['evidence'][-1]:
                assert (r['c_hp'],r['after'][0]if r['after']else r['terminal'])==values
                if r['terminal']==0:assert r['score']==0 and r['c']>0
                else:assert r['score']==r['c']and r['after'][2]>1
        a,b=[freeze['w1721Boss',i] for i in (5,7)]
        assert cards(a[0]['board'])==cards(b[0]['board'])
        assert a[0]['detail'][4]!=b[0]['detail'][6]
        assert a[1]['board']['hand']!=b[1]['board']['hand']
        c=get(W/'inspect/w1721Boss.gz')['result']['world']['search_log'][0]['f6']
        assert c['traces'][5][0]['bound']['discard']!=c['traces'][7][0]['bound']['discard']
        a=get(W/'inspect/choice-None.gz');tape=get(R.parent/'combat-frontier-4/trial/0-72-F.gz')['result']['tape']
        g0=sim(a,tape)
        assert g0==get(ROOT/'counter/gambit.gz')
        assert g0[-1]['paid']==[[95,82],[82,0]] and g0[-2]['board']['block']==0
        assert g0[9]['board']['block']==52 and g0[10]['board']['block']==0
        assert not g0[10]['paid']and dict(g0[10]['board']['powers'])['TheGambit']==1
        g1=get(W/'paired1/choice-native.gz')['frames']
        assert g1[8]['board']['choice']['options'][1][0]=='UltimateDefend'and g1[9]['index']==1
        assert g1[-1]['settled']>0
        v=get(W/'inspect/phase-None.gz')
        fs=get(W/'paired1/phase-native.gz')['frames']
        j=12
        delay=sim(v,v['offline']['audit_force']+[2])
        assert len(active(delay[-1]['board']))==1
        delayed=sim(v,v['offline']['audit_force']+[2,delay[-1]['detail'].index('EndTurn')])
        assert len(active(fs[13]['board']))==4 and len(active(fs[12]['board']))==1
        print('spawn',active(fs[13]['board']),active(delayed[-1]['board']),delayed[-1]['paid'])
        print('gambit',g1[-1]['settled'],g0[10]['paid'])
    print('queries',len(samples),Counter((x['id'],x['j'])for x in allrows))
    record(W/(name+'.gz'),dict(paths={k+'-'+str(i):v for (k,i),v in freeze.items()},gambit=g0,delay=delayed))
    table('PRICE',samples);table('THREAT',allrows)
if __name__=='__main__':facts(sys.argv[1])
