"""Pre-freeze DEV compatibility at the selection boundary. Includes a negative test."""
from host10 import *
def check():
    verify()
    sig=[]
    def board(h):return dict(end=dict(hp=h,enemies=[],potions=[]))
    req=dict(count=3,agreed=1,width=2)
    assert short([board(2),board(3),board(3)],[6,7,8],req)==[[0,-1.]]
    try:short([board(1)]*3,[1,2,math.nan],req)
    except AssertionError:pass
    else:raise AssertionError('NaN not rejected')
    survey=nine.get('dev/survey.json')['rows']
    with closing(Host(sys.argv[1])) as h:
        for d in sorted(survey,key=lambda t:t['j']):
            c=d['cell'];j=d['j']
            if j>=2 and (d['gate'] or c not in CELLS[:2]):continue
            key=f"dev/compat/{c}-{j}.gz"
            r=p.development(h,d['pos'])
            if not (OUT/key).exists():
                x=h.play(r,{})
                save(key,orjson.dumps(dict(public=r['public'],result=x,tag=sys.argv[1])))
            x=get(key)['result']
            if not d['gate'] and c in CELLS[:2]:
                y=nine.get(f"dev/old/{c}-{j}.gz")['old']
                m=x['math']
                assert all(m[k]==y[k] for k in ['tape','paid','settled','death','law'])
                for a,b in zip(m['quotes'],y['quotes'],strict=True):
                    assert all(a[k]==b[k]for k in ['j','quote','word','state','path','fee','m'])
                    assert all(a['report'][k]==b['report'][k]for k in ['F','L','M'])
                sig.append(('G',sum(a['m'] for a in m['quotes'])))
            elif x['backend']=='v30':
                assert c=='1Elite' and not d['gate'] and not x['math']['off']
                sig.append(('math-expanded',len(x['tape'])))
            else:
                sc=get(f'scout/{c}-{j}.gz')
                assert sc['public']==r['public']
                assert x['tape']==sc['tape'] and x['settled']==sc['settled']
                sig.append(('P',len(x['tape'])))
    assert sum(k=='G'for k,_ in sig)==23 and sum(n for k,n in sig if k=='G')==996
    info('compat',Counter(k for k,n in sig),save('compat.json',dict(tag=sys.argv[1],sizes=sig)))
if __name__=='__main__':check()
