"""Rule-facing differential tests and controls. Synthetic contrasts test encoding only."""
from samples5 import *
from copy import deepcopy
from n5_support5 import signatures
def checkframes(tag):
    rows=[]
    for f in sorted((OUT/'transfer/reveal').glob('*.gz')):
        t=get(f)
        for x in t['response']['rows']:
            for z in x.get('rows',[]):
                if z['z'] and len(z['z']['bag'])>1 and len(z['z']['enemies'])>=2 and z['z']['hand']:
                    rows.append(z)
    a=rows[0]
    changes=[]
    def add(mark,x,y,same=False):
        changes.append([mark,deepcopy(x),deepcopy(y),same])
    add('audit',a,dict(a,paid=[[10,0]],c=10,path=[1],key='arbitrary',y=[],pi=.1,ticket=9),True)
    b=deepcopy(a);b['z']['bag'].reverse();add('bag iteration',a,b,True)
    b=deepcopy(a);b['z']['hand'][0]['cost']+=1;add('one cost',a,b)
    for zone in ['top','bottom','hand','discard','exhaust','play']:
        b=deepcopy(a);q,n=b['z']['bag'].pop()
        if n>1:b['z']['bag'].append([q,n-1])
        b['z'][zone].append(q);add('bag to '+zone,a,b)
    b=deepcopy(a);b['mem']['bombs']=[[1,40]]
    c=deepcopy(a);c['mem']['bombs']=[[3,40]];add('bomb turns',b,c);add('unspent listener',a,c)
    b=deepcopy(a);b['z']['powers']+=[['Strength',3],['SetupStrike',3]]
    c=deepcopy(a);c['z']['powers']+=[['Strength',3]];add('temporary',b,c)
    b=deepcopy(a);b['z']['powers'].append(['Rage',3])
    c=deepcopy(a);c['z']['powers'].append(['Thorns',3]);add('on attack vs on hit',b,c)
    for key in ('intent','visible_intents','previous_intent'):
        b=deepcopy(a);b['z']['enemies'][0][key]=['phase-test'];add('enemy '+key,a,b)
    for j in [0,1]:
        b=deepcopy(a);b['z']['enemies'][j]['powers'].append(['Vulnerable',2])
        if j:add('enemy binding',b,c)
        c=b
    b=deepcopy(a);b['mem']['counters'][1]+=1;add('card starts',a,b)
    b=deepcopy(a);b['mem']['hits'][0][1]+=1;add('hit history',a,b)
    add('pending target',dict(a,target=0),dict(a,target=1))
    b=deepcopy(a);b['mem']['owed']=2;add('pending count',a,b)
    b=deepcopy(a);b['mem']['retained']=[0];add('retained',a,b)
    pairs=[r for k,b,c,ok in changes for r in (b,c)]
    dest=OUT/'audit'/tag/'tests.bin';dest.parent.mkdir(exist_ok=True,parents=True)
    p=subprocess.run([OUT/'native/live1/nnue5.exe',dest],input=raw(pairs)+b'\n',stdout=-1,check=True)
    assert int(p.stdout)==len(pairs)
    l,x,y,k=readbin(dest,[[0,0,0,0,0,0,[[0,0,0,0]]*len(pairs)]])
    sig=signatures(l,x,y)
    q=subprocess.run([OUT/'cold/cpu1/cold.exe',OUT/'weights/a51/model.bin','0',dest],stdout=-1,check=True)
    quotes=np.fromstring(q.stdout.split(b'Z ')[0],sep=' ').reshape(-1,2)
    diffs=[]
    for j,(mark,b,c,eq)in enumerate(changes):
        i=2*j
        assert (sig[i]==sig[i+1])==eq,mark
        ds=abs(quotes[i]-quotes[i+1])
        if eq:assert ds[0]<.002 and ds[1]<.00002
        diffs.append(dict(check=mark,same=int(eq),paid_abs=ds[0],death_abs=ds[1]))
    print(len(diffs),diffs[:2])
    save(dest.parent/'diff.json',diffs)
    return diffs
def checkmath(tag):
    # Reconstruct one entire fit block via the live reader after the sentinel change.
    orig=get('data/maths/000.gz')
    dest=OUT/'audit'/tag/'math.bin'
    m,d=mathbatch('net3',orig['shelf'],orig['keys'],dest)
    assert m==orig['meta'] and digest(dest)==orig['binary']
    save(dest.parent/'math.json',dict(n=orig['stat']['n'],hash=orig['binary']))
    print(orig['stat']['n'])
if __name__=='__main__':
    tag=sys.argv[1];diffs=checkframes(tag);checkmath(tag);table('CONTRAST.csv',diffs)
