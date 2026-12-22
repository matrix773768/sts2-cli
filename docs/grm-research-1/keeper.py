"""Independent keeper. Materialize controller inputs, demonstration prefixes, and answer-free calls."""
from exam_spec import *
def bank(live):
    if live:
        h,cfg=run_id(True)
        p=js('plan.json')['vault']
        assert fh(D/'vault/random.key')==p['key'] and fh(D/'vault/data.gz')==p['data']
        return unpack(D/'vault/data.gz')
    return visible('development')
def general(z):
    rows=pool_rows(z)
    for k,v in sorted(z['pairs'].items()):
        for i,(four,info)in enumerate(v):
            for j,(q,w,y) in enumerate(four):rows.append(('four|'+k,4*i+j,Question(*q),w,y))
    return rows
def wordset(z,word):
    rows=[(r,j,Question(*q),w,y) for r,u in z['adapt'][word].items()if r!='support' for j,(q,w,y)in enumerate(u)]
    for name,i,q,w,y in pool_rows(z,4):
        if name.startswith(('familiar','early')):rows.append(('old-'+name,i,q,w,y))
    return rows
def calls(rows):
    return [(q,int(w[3]))for name,i,q,w,y in rows]
def generate(live):
    check()
    h,cfg=run_id(live)
    if live:assert not Path('revealed.json').exists()
    z=bank(live)
    from lesson import expert
    idx={}
    idx['questions']=put(h/'questions.gz',calls(general(z)))
    for word in cfg['words']:
        data=z['adapt'][word]
        demo=[(q,w[3],expert(Question(*q),w[3]))for q,w,y in data['support']]
        idx['train'+word]=put(h/('train'+word+'.gz'),demo)
        # Same support truths available to all locked learners. Their chosen
        # recipes consume only the programs and do not condition on numeric labels.
        if live:idx['labels'+word]=put(h/('labels'+word+'.gz'),[y for q,w,y in data['support']])
        idx['challenge'+word]=put(h/('challenge'+word+'.gz'),calls(wordset(z,word)))
    put(h/'sent.json',idx)
if __name__=='__main__':
    assert sys.argv[1]in ('dress','live')
    with job('keeper-'+sys.argv[1]):generate(sys.argv[1]=='live')
