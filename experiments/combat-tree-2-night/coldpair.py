"""Cold graphs with shifted allocation and the delayed effect, plus returning attacks."""
from coldextra import *
import duel2
def run():
    v=get('duel-open/48_7-Open.gz')
    s=v['steps'][4]['s']
    for a in ['Open','Pair','Drift','Delay']:
        y=get('duel-point/'+a+'.gz')
        head=dict(v['initial'],state=s)
        take('rival',a,'v52',head,duel2.candidates('Boss')[a],y['F'],'rival')
    for folder,k in [('curve59','50_2'),('curve59','50_3'),('curve61','50_4'),('curve60b','50_5')]:
        v=get(folder+'/'+k+'-Tree.gz')
        take('arc',k,'v54',v['initial'],Setup(**v['cfg']),v['calls'][0]['offers'],'rival')
def confirm():
    data=[];laws=[]
    for f in sorted((OUT/'cold/rival').glob('*.gz')):
        guard();v=get(f);z=puretree.inspect(v)
        with lawproof.observe(v['build'])as u:rows=lawproof.process(u,v)
        print(f.stem,z['checks'],z['transactions'],len(rows),flush=True)
        data.append(dict(key=v['key'],pauses=z.pop('pauses',0),**z))
        laws.extend(dict(key=v['key'],**q)for q in rows)
    assert len(data)==8
    table('COLD-RIVAL.csv',data);table('COLD-RIVAL-LAWS.csv',laws)
if __name__=='__main__':globals()[sys.argv[1]]()
