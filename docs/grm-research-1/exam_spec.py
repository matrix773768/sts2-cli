"""Fixed workload and products. Live mode is guarded by the final freeze."""
from common import *
def run_id(live):
    if live:
        f=js('freeze.json')
        assert fh('freeze.json')==Path('freeze.sha256').read_text().split()[0]
        assert all(fh(k)==v for k,v in f['code'].items())
        assert f['plan']==fh('plan.json') and f['selection']==fh('candidate-lock.json')
        return D/'accept',f
    return D/'dress',dict(arms=['flat','bind','bind96'],seeds=[30011],steps=[2048,12288],doses=[0,1,16],words=['18'],plan=fh('plan.json'))
def code_path(h,arm,seed,step,name='general'):
    return h/'output'/arm/str(seed)/str(step)/(name+'.gz')
def identity(files):
    return sha(raw([(str(k),fh(k))for k in files]))
def normalize(text):
    return [Question(*q) for q in text]
def loops(cfg):
    for arm in cfg['arms']:
        for s in cfg['seeds']:
            for stage in cfg['steps']:
                yield arm,s,stage
def tests(cfg,step):
    yield 'general'
    if step in (2048,12288):
        for word in cfg['words']:
            for n in cfg['doses']:yield 'w%s-%d'%(word,n)
def cold(cfg,step,test):
    return step==12288 and test=='general' or test=='general' and step==2048 or test=='w%s-16'%cfg['words'][0]
