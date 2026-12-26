from survey7 import *
DEV='13729 30569 22513 13201 13281 12089 4553 23913 21418 3369 466 18290 3745 27745 11649 15529 4785 8753 9753 29937 15745 11369 13353'.split()
TRANSFER='29073 23265 19306 27641 14377 5121'.split()
def select():
    rows=pins();sub={r['rank']:r for r in rows7()}
    history=cases();known={v['donor']for v in history+panel()};out=[]
    def add(r,role,target):
        out.append(dict(rank=r['rank'],key=sha(raw([r['entry'],r['donor']])),target=target,role=role))
    for i in [1,2,6,17]:add(history[i-1],'reg',history[i-1]['case'])
    for k in DEV+TRANSFER:
        r=sub[k]
        assert r['target']and not r['used']and (r['part']=='probe')==(k in TRANSFER)
        assert r['donor']not in known,k
        known.add(r['donor']);add(r,'transfer'if k in TRANSFER else 'dev',PP if r['pp']else r['names'][0])
    save('panel.gz',out)
    save('pilot.json',dict(at=now(),tier='L+',primary='exhaust -> block and draw, block -> retaliation, early draw -> auto attack, discard retrieval before opening hand',later='Juggling',basis='Four native sequences, four matched R6 quotes, 18 potion grants and 36 base/upgraded installs. One independent generated power and compact typed continuations.',seeds=read(Z/'pre.json')['qseeds'],selection=hashfile(Z/'panel.gz'),design=hashfile(H/'select7.py'),inputs={k:hashfile(Z/k)for k in ('pre.json','lead.gz','facts.gz','survey.gz','public.gz')},resource=gate()))
    print(len(out))
def chosen7():
    rows={r['rank']:r for r in pins()}
    t=read(Z/'panel.gz');assert hashfile(Z/'panel.gz')==read(Z/'pilot.json')['selection']
    return [dict(rows[v['rank']],**v,case=f'P{j:02d}')for j,v in enumerate(t,1)]
if __name__=='__main__':select()
