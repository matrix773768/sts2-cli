"""The public estimators. Requires NumPy for scoring, PyTorch only for training the value network."""
from pathlib import Path
import sys
from collections import Counter
import numpy as np
import hashlib
try:
    import orjson
except ImportError:
    orjson=None
import json

BASE=Path(__file__).resolve().parent
for lib in ('outer-replay-3','outer-replay-4'):
    sys.path.insert(0,str(BASE.with_name(lib)))
from rp_vector4 import encode
BOSSES=('AEONGLASS_BOSS','QUEEN_BOSS','TEST_SUBJECT_BOSS')

def sig(x):
    # For the model's string tokens, stdlib JSON and orjson UTF8 coincide.
    if orjson is not None:
        raw=orjson.dumps(x,option=orjson.OPT_SORT_KEYS)
    else:
        raw=json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
    return hashlib.sha256(raw).hexdigest()

ALLOWED={'cards','tinker_history','counters','relics','hp','cap','gold','belt','potions','tail','fairy'}

def normalized(x):
    assert set(x)==ALLOWED
    return dict(x,hp=x['cap'],potions=[t for t in x['potions'] if t[1]=='FairyInABottle'])

def scalar(x):
    return [x['cap']/120,x['gold']/500,x['belt']/4,float(x['tail']),float(x['fairy']),
            len(x['relics'])/20,len(x['cards'])/32,sum(c['level']>0 for c in x['cards'])/12]

def vector(x,only=False):
    x=normalized(x)
    z=scalar(x)
    if only:
        return z
    cards=x['cards']
    return [*z,*encode(x,BOSSES[0])[1],
        sum(c['card_type']=='Power' for c in cards)/6,sum(c['cost']==0 for c in cards)/12,
        sum(max(0,c['cost']) for c in cards)/40,sum(c['block'] for c in cards)/70,
        sum(c['damage'] for c in cards)/150,sum(bool(c['enchantments']) for c in cards)/8]

def fit(data,only=False):
    import torch
    from torch import nn
    torch.set_num_threads(1)
    torch.manual_seed(60321)
    X=torch.tensor(np.array([vector(r['x'],only) for r in data]),dtype=torch.float32)
    Y=torch.tensor([r['y'] for r in data],dtype=torch.float32)
    freq=Counter(r['seed'] for r in data)
    w=torch.tensor([1/(len(freq)*freq[r['seed']]) for r in data])
    net=nn.Sequential(nn.Linear(X.shape[1],32),nn.Tanh(),nn.Linear(32,6))
    opt=torch.optim.AdamW(net.parameters(),lr=.012,weight_decay=.06)
    loss_curve=[]
    for it in range(72):
        opt.zero_grad()
        hat=net(X)
        bce=nn.functional.binary_cross_entropy_with_logits(hat[:,:3],Y[:,:3],reduction='none')
        aux=(torch.sigmoid(hat[:,3:])-Y[:,3:]).square()
        loss=((bce+aux).mean(dim=1)*w).sum()
        loss.backward()
        opt.step()
        if it%10==0 or it==71:
            loss_curve.append([it,float(loss.detach())])
    weights=[p.detach().numpy().tolist() for p in net.parameters()]
    return dict(weights=weights,only=only,curve=loss_curve,worlds=sorted(freq),inputs=sig(data),
        sources=Counter(t['source'] for t in data),epochs=72,win='three BCE',aux='per enemy progress MSE')

class Value:
    def __init__(self,model):
        self.W,self.b,self.V,self.c=[np.array(a) for a in model['weights']]
        self.only=model['only']

    def predict(self,states):
        x=np.asarray([vector(v,self.only) for v in states])
        h=np.tanh(x@self.W.T+self.b)
        return 1/(1+np.exp(-np.clip(h@self.V.T+self.c,-40,40)))

    def __call__(self,states):
        return self.predict(states)[:,:3].mean(axis=1)

def menu(m):
    # Only current visible and deterministic on-add facts. No native instance ids.
    return [dict(display=c['display'],stored=c['stored']) for c in m['options']]

def add(state,c):
    assert set(state)==ALLOWED and set(c)=={'display','stored'}
    if c['stored'] is None:
        return state
    return dict(state,cards=state['cards']+[c['stored']])

def alternatives(state,options):
    assert len(options)==4 and options[-1]['stored'] is None
    return [add(state,c) for c in options]

def state_at(u,picks):
    x=u['public']
    for j,i in enumerate(picks):
        x=add(x,menu(u['menus'][j])[i])
    return x

def greedy(value):
    return lambda state,options,step:value(alternatives(state,options))

def rollout(u,policy,prefix=()):
    seq=list(prefix)
    x=state_at(u,prefix)
    trace=[]
    for j in range(len(prefix),len(u['menus'])):
        opts=menu(u['menus'][j])
        scores=np.asarray(policy(x,opts,j))
        assert scores.shape==(4,) and np.isfinite(scores).all()
        i=int(scores.argmax())
        trace.append(dict(step=j,state=sig(x),options=sig(opts),scores=scores.tolist(),pick=i))
        seq.append(i)
        x=add(x,opts[i])
    return seq,trace

def simple(state,options,step):
    # Public, fixed efficiency rule: front-loaded attack/block, bonus for power or upgrade.
    return [0. if c['stored'] is None else (card['damage']+card['block'])/(1+max(0,card['cost']))
            +3*(card['card_type']=='Power')+2*min(1,card['level'])-4
            for c in options for card in [c['stored']]]

def cardvec(state,c):
    card=c['stored']
    if card is None:
        return np.zeros(12+128)
    base=np.array([1.,min(1,card['level']),card['cost']/2,float(card['cost']==0),
        card['damage']/12,card['block']/8,card['replay']/3,float(bool(card['enchantments'])),
        *(float(card['card_type']==k) for k in ('Power','Skill','Attack')),
        min(2,sum(t['kind']==card['kind'] for t in state['cards']))/2])
    hot=np.zeros(128)
    i=int(sig(card['kind'])[:8],16)
    hot[i%128]=1. if i&256 else -1.
    return np.r_[base,hot]

def qx(state,options,step,warm):
    assert type(step) is int and 0<=step<4
    after=alternatives(state,options)
    D=np.array([cardvec(state,c) for c in options])
    # Interactions involve only the present deck, visible offer set and ordinal.
    deck=state['cards']
    ctx=np.array([step/3-.5,len(deck)/32-1,
        sum(t['card_type']=='Power' for t in deck)/6-.6,
        sum(t['block']>0 for t in deck)/10-.7,
        sum(t['cost']==0 for t in deck)/8-.5])
    core=D[:,:12]
    cross=np.einsum('ij,k->ijk',core,ctx).reshape(4,-1)
    stats=core[:3].mean(axis=0)*core
    blocks=[D,.45*cross,.35*stats]
    if warm:
        z=warm.predict(after)
        blocks.append(np.clip((z-z[3])*8,-1,1))
    return np.column_stack(blocks)

def qfit(pairs,warm):
    X,Y,W=[],[],[]
    for r in pairs:
        v=qx(r['state'],r['menu'],r['step'],warm)
        for l in r['labels']:
            a,b=l['a'],l['b']
            X.append(v[a]-v[b])
            Y.append(l['delta'])
            # Uncertainty discount with a floor; an observed tie is not certainty.
            W.append(1/(1+(l['se']/.25)**2))
    x=np.array(X)
    y=np.array(Y)
    w=np.array(W)
    coeff=np.linalg.solve(x.T@(w[:,None]*x)+12*np.eye(x.shape[1]),x.T@(w*y))
    return dict(coef=coeff.tolist(),ridge=12,warm=warm is not None,groups=len(pairs),n=len(y),
        nonzero=int(np.count_nonzero(y)),rms=float(np.sqrt(np.mean((x@coeff-y)**2))),
        null=float(np.sqrt(np.mean(y**2))),worlds=sorted({r['seed'] for r in pairs}),input=sig(pairs))

def ranker(q,warm):
    assert q['warm']==(warm is not None)
    beta=np.asarray(q['coef'])
    def predict(state,options,step):
        return qx(state,options,step,warm)@beta
    return predict
