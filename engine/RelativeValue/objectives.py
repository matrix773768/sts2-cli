"""Menu-balanced residual targets and frozen-compatible candidate arrays."""

from dataclasses import dataclass

import numpy as np
import torch

from fv_learning import error_summary, pad_lists
from fv_model import collate_context, encode_context, residual_state_rows


def menu_losses(prediction, target, mask):
    error=(prediction-target) * mask
    count=mask.sum(1).clamp_min(1)
    center=error.sum(1)/count
    absolute=(error.square().sum(1)/count).mean()
    relative=(((error-center[:,None]).square()*mask).sum(1)/count).mean()
    return absolute,relative


@dataclass
class MenuPanel:
    rows: torch.Tensor
    contexts: dict
    old: torch.Tensor
    targets: torch.Tensor
    index: torch.Tensor
    valid: torch.Tensor
    legal: torch.Tensor
    roots: list

    def forward(self,model,table,groups,family,menu_ids):
        mapping=self.index[menu_ids]
        live=mapping>=0
        ix=mapping[live]
        prediction=self.old[menu_ids]
        if len(ix):
            estimate=model(table,self.rows[ix],groups,*(t[ix] for t in self.contexts[family]))
            prediction=prediction.masked_scatter(live,prediction[live]+estimate)
        return prediction


def make_menus(roots,inv):
    n=len(roots)
    assert n
    context={'B':[],'C':[]}
    rows=[]
    original=np.zeros((n,4),np.float32)
    target=np.zeros_like(original)
    index=np.full((n,4),-1,np.int64)
    valid=np.zeros((n,4),bool)
    legal=np.zeros_like(valid)
    for i,root in enumerate(roots):
        for j,c in enumerate(root['candidates']):
            b=c['board']
            original[i,j]=c['old']
            target[i,j]=c['target']
            valid[i,j]=True
            terminal=b.get('terminal',False)
            if terminal:
                assert c['target']==c['old']==b['hp']
            else:
                index[i,j]=len(rows)
                rows.append(residual_state_rows(b,root['deck'],inv))
                context['B'].append(encode_context(b))
                context['C'].append(encode_context(b,c['packet']))
            legal[i,j]=not terminal or b['hp']>0
        if not legal[i].any():legal[i]=valid[i]
    args=[torch.from_numpy(x) for x in (original,target,index,valid,legal)]
    return MenuPanel(torch.from_numpy(pad_lists(rows)),{k:tuple(torch.from_numpy(v) for v in collate_context(x)) for k,x in context.items()},
                     *args,roots)


@torch.inference_mode()
def menu_prediction(panel,model,family,table,groups):
    if model is None:return panel.old.numpy()
    return torch.cat([panel.forward(model,table,groups,family,ix)
                      for ix in torch.arange(len(panel.roots)).split(128)]).numpy()


def per_menu(pred,true,valid,legal):
    gap_abs=[]
    gap_square=[]
    sign=[]
    common=[]
    center=[]
    pick=[]
    regret=[]
    index=[]
    for i,(p,t,m,ok) in enumerate(zip(pred,true,valid,legal,strict=True)):
        filled=np.flatnonzero(m)
        options=np.flatnonzero(ok)
        d=p[filled]-t[filled]
        pair=np.triu_indices(len(d),1)
        diff=(d[:,None]-d)[pair]
        actual_gap=(t[filled,None]-t[filled])[pair]
        predicted_gap=(p[filled,None]-p[filled])[pair]
        kinds=actual_gap!=0
        accuracy=np.where(predicted_gap*actual_gap>0,1.,np.where(predicted_gap==0,.5,0.))
        common.append(float(d.mean()))
        center.append(float(np.mean((d-d.mean())**2)))
        gap_abs.append(float(np.abs(diff).mean()))
        gap_square.append(float(np.square(diff).mean()))
        sign.append(float(accuracy[kinds].mean()) if kinds.any() else None)
        selection=int(options[np.argmax(p[options])])
        index.append(selection)
        pick.append(float(t[selection]))
        regret.append(float(t[options].max()-t[selection]))
    return dict(common=common,center=center,gap_mae=gap_abs,gap_square=gap_square,
                sign=sign,pick=pick,regret=regret,index=index)


def diagnostics(pred,panel):
    truth=panel.targets.numpy()
    mask=panel.valid.numpy()
    rows=per_menu(pred,truth,mask,panel.legal.numpy())
    with_sign=[x for x in rows['sign'] if x is not None]
    err=error_summary((pred-truth)[mask])
    stats=dict(menus=len(rows['common']),point=err,common_bias=float(np.mean(rows['common'])),
               common_rmse=float(np.sqrt(np.mean(np.square(rows['common'])))),
               centered_rmse=float(np.sqrt(np.mean(rows['center']))),
               gap_mae=float(np.mean(rows['gap_mae'])),gap_rmse=float(np.sqrt(np.mean(rows['gap_square']))),
               rank_accuracy=float(np.mean(with_sign)) if with_sign else None,rank_menus=len(with_sign),
               chosen_hp=float(np.mean(rows['pick'])),regret=float(np.mean(rows['regret'])))
    return stats,rows


def verify_objective():
    p=torch.tensor([[6.,2.,3.,999.],[8.,1.,999.,999.]],requires_grad=True)
    y=torch.tensor([[1.,4.,3.,0.],[5.,3.,0.,0.]])
    mask=torch.tensor([[1,1,1,0],[1,1,0,0]],dtype=torch.bool)
    a,r=menu_losses(p,y,mask)
    manual=[]
    for v in (p-y)[0,:3],(p-y)[1,:2]:
        distance=(v[:,None]-v).square()
        manual.append(distance.sum()/(2*len(v)**2))
    assert torch.allclose(r,torch.stack(manual).mean())
    assert torch.allclose(r,menu_losses(p+torch.tensor([[19.],[-3.]]),y,mask)[1])
    (a+r).backward()
    assert torch.count_nonzero(p.grad[~mask]).item()==0
    return dict(pair_identity=True,root_shift_invariant=True,zero_padding_gradient=True)
