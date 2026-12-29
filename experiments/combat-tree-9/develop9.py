"""Retrospective DEV inspection. No evaluation prefixes, worlds or labels."""
from cost9 import *
def inventory():
    tests=get('dev/a4-tests.json')
    rawrows=[];counts=Counter();solo=Counter();both=Counter();first=Counter();combinations=Counter()
    for r in get('dev/survey.json')['rows']:
        case='%s-%d'%(r['cell'],r['j'])
        bars=set(r['flags'])
        gate=(r['gate']or ['pass'])[0]
        first[gate]+=1
        if gate.startswith(('card.','potion.','panache.','bind.')):bars.add(gate.split('.')[0])
        if not bars-{'legacy_route'}and gate!='pass':bars.add(gate)
        counts.update(bars)
        if len(bars)==1:solo.update(bars)
        without=bars-{'legacy_route'}
        if len(without)==1:both.update(without)
        combinations[len(bars)]+=1
        v=get(f'dev/finaldev/{case}.gz')
        st=stats(v)
        rawrows.append(dict(key=case,enc=r['enc'],route=int(r['cell']in CELLS[:2]),legacy=gate,flags='|'.join(sorted(bars)),n=len(bars),
            deck=r['deck'],foes=r['enemies'],legal=r['menu'],won=int(v['won']),same=st['checks'],m=st['m'],g=st['g'],ms=round(st['ms'],4)))
    exclusive(DOC/'DEVELOPMENT.csv',csvbytes(rawrows))
    info('physical',len(rawrows),'counts',counts,'solo',solo,'after removing route',both,'multi',combinations)
    switches=[dict(flag=k,n=v,solo=solo[k],after_route=both[k])for k,v in counts.most_common()]
    exclusive(DOC/'BLOCKERS.csv',csvbytes(switches))
    return tests,rawrows
def run(tag):
    locked(tag)
    tests,rows=inventory();closed=[];calls=Counter()
    with closing(Examiner(tag))as h:
        for r in get('dev/survey.json')['rows']:
            case='%s-%d'%(r['cell'],r['j'])
            x=get(f'dev/finaldev/{case}.gz');q=sample(r['pos'])
            only=h.ask(**q,closed=True)
            if 'gap'in only:assert only['gap'].startswith('disabled/')
            else:assert only['tape']==x['tape']
            y=h.ask(**q,inspect=True,audit_salt=3613+r['j'])
            # DEV originally ran in inspect mode. Normalize this counter only.
            for row in x['rows']:
                if row['s']:
                    w=row['s']['work']
                    assert w['checks']==w['m']+w['g']
                    w['checks']=0
            v=check_again(x,y,True)
            closed.append(dict(key=case,disabled=only.get('gap','complete'),**v))
            calls.update(v)
    exclusive(OUT/f'review/{tag}/strict_dev.json',closed)
    info('DEV',Counter(r['disabled'].split('/')[0]for r in closed),calls)
if __name__=='__main__':run(sys.argv[1])
