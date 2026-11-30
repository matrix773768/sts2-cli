"""Quantify inherited critic error and verify atomic vs outside credit on the frozen weights."""
from pilot import *
from credit import COMBAT

def main():
    model,_,_=init(SOURCE)
    out={}
    # interval starts at a real choice, including any autonomous settlement in that transition
    rows=[[[0],None,None,0,None,None,.10,.02,0.],[[COMBAT],None,None,0,None,None,.07,.30,0.],
          [[0],None,None,0,None,None,.12,.50,0.]]
    outside_gae(rows)
    assert np.isclose(rows[0][8],.02+.30+.12-.10+.97*(.50-.12))
    assert np.isclose(rows[2][8],.38)
    runner=Runner(ENGINE,WORK/'critic',3)
    model.export(runner.weights)
    for task in ('A','C'):
        results=[];deltas=[];returns=[]
        for i in range(4):
            runs,data=runner.collect(runjobs(85500000+i*10,10,'sample',task),True)
            assert len(data)==sum(len(r['actions']) for r in runs if r['status'] in VALID)
            for d in data:
                deltas.append(d[8]);returns.append(d[6]+d[8])
            for ix in range(0,len(data),384):
                group=data[ix:ix+384]
                with torch.no_grad():
                    scores,values=model(group)
                    lp=scores.log_softmax(-1)[torch.arange(len(group)),[d[4] for d in group]]
                    results.append(max((lp-torch.tensor([d[5] for d in group])).abs().max().item(),
                                (values-torch.tensor([d[6] for d in group])).abs().max().item()))
        out[task]=dict(n=len(deltas),pre_update_target_mse=np.mean(np.square(deltas)),
             mean_target=np.mean(returns),mean_prediction=np.mean(np.subtract(returns,deltas)),max_parity=max(results))
    write(HERE/'critic.json',out)
if __name__=='__main__':main()
