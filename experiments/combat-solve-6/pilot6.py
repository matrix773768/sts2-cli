from ctx6 import *
import access,inspect
def extract():
    root=CC/'ironclad'
    specs=(root/'specs.rs').read_text('utf8')
    def names(k):
        part=specs.split('fn ironclad_'+k+'_specs()')[1].split(']'+chr(10)+'}')[0]
        return re.findall(r'super::(\w+)::spec\(\)',part)
    out=[];src=[]
    for n in names('combat_generatable'):
        p=root/(n+'.rs');src.append(p)
        t=p.read_text('utf8').split('fn spec()')[1]
        out.append(('red',re.search('card_type: CardType::(\\w+)',t)[1],re.search('id: CardId::(\\w+)',t)[1],n))
    assert names('attack')==[n for _,k,_,n in out if k=='Attack']
    t=(CC/'colorless/helpers.rs').read_text('utf8').split('fn colorless_combat_generatable_card_ids()')[1].split('\n}')[0]
    ids=re.findall(r'CardId::(\w+)',t)
    ids.insert(ids.index('MindBlast')+1,'MyShinies')
    catalog=read(J/'build/catalogB/meta.json')['rows']
    assert [list(x[:3])for x in out]==[x[:3]for x in catalog if x[0]=='red']
    assert ids==[x[2]for x in catalog if x[0]=='white']
    assert len(set(r[2]for r in catalog))==len(catalog)==129
    src+=list((CC/'colorless').glob('*.rs'))+[CC/'v0111.rs',root/'specs.rs',CC/'spec_index.rs']
    src+=[CORE/n for n in ['dotnet_rng.rs','lib.rs','cards.rs','combat_loop.rs','hooks.rs','card_effects.rs','potions.rs']]
    src+=list((CC.parent/'potions/dispatch').glob('*.rs'))
    return catalog,{f.relative_to(CR).as_posix():hashfile(f)for f in src}
def run():
    assert git('rev-parse','HEAD')==BASE and not git('diff','--name-only') and not git('diff','--cached','--name-only')
    assert git('branch','--show-current')=='research/m1-rep-9d2a'
    print(gate())
    locked5();pinned(True);auth=access.load_dev()
    print(inspect.getsource(case)[:550],domain('diagnostic')[:1])
    kit=Path.home()/'Downloads/COMBAT-SOLVE-6.zip'
    with zipfile.ZipFile(kit)as z:
        for n in z.namelist():assert z.read(n)==(KIT/Path(n).name).read_bytes()
    rows=parent();u=New('b1')
    try:
        cat,sources=extract()
        cards=read(J/'generated/offers/AttackPotion.gz')['cards']
        print('Types',Counter((k,t)for k,t,*_ in cat))
        for k,t,n,*_ in cat:
            if t=='Attack'and k=='red':print(n,math5.val(cards[n]),cards[n]['tags'])
        for k in ('Attack','Skill','Power','Colorless'):
            print(k,[n for a,t,n,*_ in cat if ('Colorless'if a=='white'else t)==k and n not in math5.KINDS])
        data=read(Z5/'quotes/b1-all.gz');groups=Counter();out=[]
        holds={r['donor']for r in panel()}
        tables={}
        for name in ['MOVEMENT','GATES','BLOCKS','BATTLES']:
            with (D5/(name+'.csv')).open()as f:tables[name]=list(csv.DictReader(f))
        for r,row,m,c in zip(rows,data,tables['MOVEMENT'],tables['GATES'],strict=True):
            access.require_dev(auth,r['entry'],r['donor'])
            assert sha(raw([r['entry'],r['donor']]))==row['key']and m['id']==c['id']==row['key'][:16]
            b=set(row['domain']['blocks']);assert '|'.join(sorted(b))==m['blocks']
            if b and b<={'generation.attack','potion.AttackPotion','pair.codec'}:
                out.append(r)
                groups[(r['part'],r['room'],'B' if 'generation.attack'in b else 'P',r['donor']in holds or r['used'])]+=1
        print('target',len(out),groups)
        print('sample fields',rows[0].keys())
        print(Counter(v['foe']for v in out),Counter(p for v in out for p in v['extra']),Counter(p for v in out for p in v['pots']))
        print('history',[(r['case'],r['rank'])for r in panel()if r['case']in ('S22','S35')])
        files=[J/'build/catalogB/meta.json',J/'generated/offers/AttackPotion.gz',Z5/'quotes/b1-all.gz',Z5/'lock.json',Z5/'closed.json',Z5/'panel.gz',Z4s/'scope-candidate.gz',access.RECEIPT]
        save('pre.json',dict(head=BASE,at=now(),kit=hashfile(kit),source=sources,inputs={p.relative_to(W).as_posix():hashfile(p)for p in files},config=CONFIG,snapshot=gate(),oldbinary=read(Z5/'lock.json')['binary']))
    finally:u.close()
if __name__=='__main__':run()
