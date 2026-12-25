from base import *
import random
class Lab:
    def __init__(self):
        self.p=subprocess.Popen([native(),'lab'],stdin=-1,stdout=-1)
    def __call__(self,**kw):
        self.p.stdin.write(raw(kw)+b'\n');self.p.stdin.flush()
        return orjson.loads(self.p.stdout.readline())
    def start(self,s):return self(seed=s,init=True)[0]
    def close(self):
        self.p.stdin.close()
        assert self.p.wait()==0
NAMES2=['StrikeIronclad','DefendIronclad','Bash','AscendersBane']
def kind(c):
    assert not c['level'];return (NAMES2+CARDS).index(c['kind'])
def counts(cards,bag=False):
    v=[0]*10
    for c,n in (cards if bag else ((x,1)for x in cards)):v[kind(c)]+=n
    return tuple(v)

import host
def slim(w):
    logs=[]
    for x in w['search_log']:
        v={k:x[k]for k in ['step','turn','chosen','count','scores','por_decision','stats','actor','score_only','proposer','chance_override','legal']if k in x}
        v['options']=[a['actions']for a in x['options']]
        logs.append(v)
    return dict(log=logs,por=w['por'],steps=w['steps'],world=w['world'],status=w['status'],tape=w['tape'],end=[(v['win'],v['hp'])for v in w['settled']],raw_digest=sha(raw(w)))
