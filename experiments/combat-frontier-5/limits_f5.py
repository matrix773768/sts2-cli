"""End-of-turn outcomes of provisional block queries. No connection to policy."""
from hub5 import *
def run():
    setup()
    with closing(pv.g.Probe('g3'))as g:
        groups=Counter()
        for x in csv.DictReader((D/'PROPOSALS.csv').open(encoding='utf-8-sig')):
            if int(x['paidAtEnd'])==0:continue
            id=x['id']
            q=get(W/x['group']/f'c/{id}.gz')
            j=int(x['j']);moves=list(map(int,x['path'].split('.')))
            obs=g(**pv.hdr(q['b']),actions=q['result']['world']['tape'][:j]+moves,init=True)
            assert sig(obs[j:])==x['frame']
            u,v=obs[-2:]
            board=u['board']
            key=(id,j)
            if not groups[key]:
                print(key,v['paid'],[i['kind']for i in board['hand']],str(board['powers'])[:130],[(i['kind'],i['attack'],i['powers'][:4])for i in board['enemies']],flush=True)
            groups[key]+=1
            record(W/'counter'/f"{id}-{j}-{x['k']}.gz",obs[j:])
        print(groups)
        a=get(W.parent/'combat-frontier-4/trial/0-72-F.gz')['result']
        z=get(W/'cases/c/w0971Boss.gz')
        tape=a['tape']
        frames=g(**pv.hdr(z['b']),actions=tape,init=True)
        assert frames[-1]['settled']==a['settled']==0
        print([o['detail'][i]for o,i in zip(frames,tape)][:4],frames[-1]['paid'],frames[-2]['board']['powers'])
        record(W/'counter/gambit.gz',frames)
if __name__=='__main__':run()
