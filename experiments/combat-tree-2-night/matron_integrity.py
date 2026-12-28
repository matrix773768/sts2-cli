"""Integer conservation for the one-turn swap, including the actual suffix and earlier certificate."""
from matron_cash import validate
from matron_report import *
def inspect(mode='verify',exact='yes'):
    validate('verify')
    x=get('mat-cash/receipt.json')
    chosen={r['arm']:r for r in csv.DictReader((DOC/'MATRON-SUM.csv').open(encoding='utf8'))}
    d=int(chosen['Oracle']['den']);v=int(chosen['Oracle']['w'])
    p=int(chosen['Press']['w']);r=int(chosen['Rotate']['w'])
    sw=list(csv.DictReader((DOC/'MATRON-SWITCH.csv').open(encoding='utf8')))
    assert len(sw)==10 and sum(int(q['states'])for q in sw)==431013
    for q in sw:
        assert int(q['unpriced'])==0 and q['upper']==q['lower'] and int(q['best'])==v
        assert int(q['den'])==d and int(q['lower'])<=int(q['before'])
        assert abs(float(q['gained'])-float(q['lost'])-(int(q['lower'])-int(q['base']))/v)<1e-14
        t=int(q['t']);a=q['prefix']
        row=fields([get(f'mat-pass/{a}/f{t}.json')],'F')[0]
        assert [int(q['before']),int(q['base'])]==row[7:9]
    low=x['table'][-1]['done'];high=x['table'][-1]['possible']
    assert p<low<=high<r
    conf=list(csv.DictReader((DOC/'MATRON-SIGHT.csv').open(encoding='utf8')))
    for h in ('18','23'):
        for a in ['Leaf','Short','Medium','Rotate','Press','Long']:
            g=[q for q in conf if q['hp']==h and q['arm']==a]
            selected,=[q for q in g if int(q['chosen'])]
            assert min(float(q['price'])for q in g)==float(selected['price'])
            assert all(abs(sum(float(q[k])for k in ('term','group','pending','fixed'))-1)<1e-9 for q in g)
    if exact=='yes':
        dst='mat-perfect'
        validate('peek',dst)
        z=get(dst+'/receipt.json')
        assert get(dst+'/plan.json')==dict(get('mat-cash/plan.json'),cap8=1000000,cap9=1000000,eps=0)
        den,w,h=fields(z['lines'],'FINAL')[0]
        assert den==d and low<=w<=high and z['table'][-1]['possible']==w
        assert all(not y['open_w'] and not y['skip'] for y in z['table'])
        assert z['table'][:7]==x['table'][:7]
        for j in range(1,9):
            old,new=(get(f'{k}/a{j}.gz')for k in ('mat-cash',dst))
            assert old['id']==new['id']
            assert all(b and (not a or a==b)for a,b in zip(old['rows'],new['rows'],strict=True))
        assert z['table'][-1]['done']==w
        if mode=='table':table('MATRON-PERFECT.csv',z['table'])
        else:
            saved=list(csv.DictReader((DOC/'MATRON-PERFECT.csv').open(encoding='utf8')))
            assert saved==[{k:str(a)for k,a in q.items()}for q in z['table']]
        print('swap',w,h,d,w/d,w/v,(w-p)/p,(w-p)/(r-p),sum(q['new'] for q in z['table']))
    print('certified',low/d,high/d,'checks',len(sw),len(conf))
if __name__=='__main__':inspect(*sys.argv[1:])
