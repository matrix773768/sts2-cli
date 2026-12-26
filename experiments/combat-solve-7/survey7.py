from pilot7 import *
def rows7():
    rows={r['rank']:r for r in pins()}
    return [dict(rows[v['rank']],**v)for v in read(Z/'facts.gz')]
def survey():
    rows=rows7()
    chosen=[r for r in rows if r['rank']in ('9753','11649','23913','12089','13729','13281')]
    old=[r for r in cases()if r['case']in ('G01','G06','G11','G17')]
    data=actual(chosen+old);bench=[]
    with prev.worker('b1')as u:
        for r in old:
            f=data[r['entry']]['f'];g=Game6(f)
            x,_=u.plan(g,g.init,1);a=x['path'][0]
            bench.append((r['case'],x['edges'],x['ns'],u.call(g,'bench',g.init,a,10000)))
        for r in chosen:
            f=data[r['entry']]['f'];b=f['board']
            print(r['rank'],[c['kind']+'+'*c['level'] for c in f['deck']],b['relics'],b['powers'],len(b['enemies']))
    print(bench)
    p=Probe('g3');out=[]
    try:
        for cards in [['JuggernautCard','DefendIronclad'],['HellraiserCard'],['DarkEmbraceCard'],['FeelNoPainCard','DarkEmbraceCard+','BurningPact']]:
            for sd in domain('diagnostic')[:240]:
                req=case(sd,7,cards);f,=p(**req);tape=[];frames=[f]
                for k in cards:
                    b=f['board'];acts=[j for j,a in enumerate(f['detail'])if a.startswith('PlayCard') and b['hand'][int(re.findall(r'\d+',a)[0])]['kind']==k.rstrip('+')]
                    if not acts:break
                    tape.append(acts[0]);f,=p(actions=acts[:1]);frames.append(f)
                else:
                    b=f['board']
                    if cards==['DarkEmbraceCard']and not any(c['kind']=='AscendersBane'for c in b['hand']):continue
                    ix=0 if b['choice']else f['detail'].index('EndTurn')
                    tape.append(ix);nf,=p(actions=[ix]);frames.append(nf)
                    y=nf['board'];print(cards,tape,y['powers'],y['energy'],y['block'],[c['kind']for c in y['hand']],y['enemies'][0]['hp'])
                    out.append(dict(req=req,tape=tape,frames=frames))
                    break
    finally:p.close()
    save('survey.gz',dict(bench=bench,out=out))
if __name__=='__main__':survey()
