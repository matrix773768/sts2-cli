"""Portable fixed-menu environment. Standard library only. No simulator, hidden RNG or oracle fallback."""
from pathlib import Path
from copy import deepcopy
from collections import defaultdict
import json
import gzip

RESULTS=Path(__file__).resolve().parent/'results'

def archive(name):
    return json.loads(gzip.decompress((RESULTS/name).read_bytes()))

class Episode:
    """The controller retains the episode. Give policies only observe()'s detached value."""
    def __init__(self,problem,horizon=4):
        if horizon not in (2,4) or horizon>len(problem['menus']):
            raise ValueError('expected a recorded two- or four-menu problem')
        self._menus=deepcopy(problem['menus'][:horizon])
        self._start=deepcopy(problem['public'])
        self.reset()

    def reset(self):
        self._state=deepcopy(self._start)
        self._taken=[]
        return self.observe()

    @property
    def done(self):
        return len(self._taken)==len(self._menus)

    @property
    def sequence(self):
        return tuple(self._taken)

    @property
    def deck(self):
        return deepcopy(self._state['cards'])

    def observe(self):
        if self.done:
            return None
        j=len(self._taken)
        options=[{'display':x['display'],'stored':x['stored']} for x in self._menus[j]['options']]
        return deepcopy(dict(state=self._state,options=options,step=j))

    def step(self,action):
        if self.done:
            raise RuntimeError('terminal')
        menu=self._menus[len(self._taken)]
        if type(action) is not int or not 0<=action<len(menu['options']):
            raise ValueError('illegal action')
        card=menu['options'][action]['stored']
        if (card is None)!=(action==menu['skip']):
            raise ValueError('malformed offer')
        if card is not None:
            # Already checked against native intake. Never upgrade or modify twice.
            self._state['cards'].append(deepcopy(card))
        self._taken.append(action)
        return self.observe()

    def play(self,policy):
        obs=self.reset()
        while obs is not None:
            scores=policy(**obs)
            if len(scores)!=len(obs['options']):
                raise ValueError('score shape')
            obs=self.step(max(range(len(scores)),key=scores.__getitem__))
        return self.sequence

class Archive:
    """Reward lookup stays outside the public policy. A missing measurement is always None."""
    def __init__(self,root=RESULTS):
        def load(name):
            return json.loads(gzip.decompress((Path(root)/name).read_bytes()))
        self._problems={v['seed']:v for v in load('problems.json.gz')}
        self._measurements=defaultdict(dict)
        blocks=load('outcomes.json.gz')+load('shadow_outcomes.json.gz')
        blocks+=load('two_fresh.json.gz')['records']
        for block in blocks:
            k=(block['seed'],tuple(block['seq']))
            assert block['tag'] not in self._measurements[k]
            self._measurements[k][block['tag']]=block['rows']

    def worlds(self,split='train'):
        return sorted(k for k,v in self._problems.items() if v['role']==split)

    def episode(self,world,horizon=4):
        return Episode(self._problems[world],horizon)

    def lookup(self,world,sequence,tag):
        return deepcopy(self._measurements.get((world,tuple(sequence)),{}).get(tag))

    def training(self):
        for (s,q),groups in self._measurements.items():
            if self._problems[s]['role']!='train':
                continue
            for tag,rows in groups.items():
                if tag in ('two','paired','repeat'):
                    yield s,q,tag,deepcopy(rows)

if __name__=='__main__':
    bank=Archive()
    s=bank.worlds()[0]
    env=bank.episode(s)
    q=env.play(lambda **o:[0,0,0,1])
    print('all skips',q,'first paired measurement',bank.lookup(s,q,'paired'))
