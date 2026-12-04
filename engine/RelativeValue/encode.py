"""Reuse the exact frozen natural C representations and cache them once per experiment."""

import sys

import numpy as np
import torch

from rg_contract import OUT, WEIGHTS, bindings, read, seal
from rg_runtime import p
from fv_learning import assign_old, load_panel, old_model, save_checkpoint
from fv_model import Inventory


def main(which):
    torch.set_num_threads(4)
    assert which in ('natural','holdout')
    inv=Inventory()
    sources=(('train',65536),('dev',None)) if which=='natural' else (('confirm',None),)
    panels={split:load_panel(split,n,inv) for split,n in sources}
    table=torch.as_tensor(np.asarray(inv.table,np.float32))
    groups=1+int(table[:,0].max().item())
    assign_old(panels.values(),old_model('cpu'),table,max(2,groups))
    where=WEIGHTS/f'{which}-encoded.pt'
    save_checkpoint(where,dict(panels=panels,table=table,inventory=inv))
    seal(f'{which}-encoding.json',dict(artifact=bindings(where),
         inputs={k:dict(source=v.source,counts=v.counts) for k,v in panels.items()}))


if __name__=='__main__':
    main(sys.argv[1])
