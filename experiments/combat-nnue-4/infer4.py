"""Read-only local NNUE-4 inference after closure.

Input is a JSON line with code, state (the admitted opening) and optional
current (the public state to evaluate). Use only already-admitted frames.
No collection, search continuation, model write or outcome feedback.
"""
from bridge4 import *

def validate(row):
    if set(row)-{'code','state','current'}:raise ValueError('unexpected field')
    s=row['state']
    code=row['code']
    if len(code)<3 or not 1<=code[1]<=16 or len(code)!=3+6*code[1]:raise ValueError('card table')
    for x in (s,row.get('current',s)):
        if len(x)!=387 or x[124]!=0:raise ValueError('requires a verified infinite-life frame')
        if any(type(v)!=int or v<0 or v>255 for v in x[3:]):raise ValueError('invalid public lane')
def quote(h,row):
    validate(row)
    data=send(h,'menu',row,*row.get('current',row['state']),'G',12,24)
    q=unpack(data['D'][0])
    assert not (q['trials'] or q['cuts'])
    out=[]
    for a in data['A']:
        z=dict(zip(A,a,strict=True))
        v=None if z['total']<0 else z['total']/1000
        out.append(dict(path=path(z),paid=z['paid'],draw=z['draw'],turn=z['turn'],choice=z['choice'],fork=z['fork'],
                        terminal=bool(z['won']),price=v,remaining=None if v is None else (z['total']-1000*z['paid'])/1000))
    return dict(index=q['ix'],path=path(q),anchor=0,autonomous=bool(q['auto']),menu=out)
@contextmanager
def reader(name='Focusa'):
    lock=get('partial-lock.json')
    assert name in lock['weights'] and lock['weights'][name]==verify_weight(name)
    assert pin(executable('v1'))==lock['binary']
    with service('v1',name) as h:yield h
def smoke():
    row=get(Z3/'pilot/plan.gz')['rows'][0]
    case=dict(code=row['code'],state=row['state'])
    with reader() as h:
        a=quote(h,case)
        assert a==quote(h,case)
        assert a['path']==a['menu'][a['index']]['path']
        for k in [dict(case,seed=0),dict(case,current=case['state'][:124]+[80]+case['state'][125:])]:
            try:quote(h,k)
            except ValueError:pass
            else:raise AssertionError('invalid input accepted')
        print('OK',len(a['menu']),a['index'])
if __name__=='__main__':
    if sys.argv[1:]==['test']:smoke()
    else:
        with reader(sys.argv[1] if sys.argv[1:] else 'Focusa') as h:
            for line in sys.stdin:
                print(json.dumps(quote(h,json.loads(line)),allow_nan=False),flush=True)
