"""Weight-free columns from rep/entities-2.0's typed sparse adapter."""
import hashlib
import json
import numpy as np
from pathlib import Path

HERE=Path(__file__).resolve().parent
INPUT_KEY=hashlib.sha256((HERE/"input-schema.json").read_bytes().replace(b"\r\n",b"\n")).hexdigest()
REPO=HERE.parents[1]
WORK=REPO.parent/"rep3c-build"
EXP=REPO/"experiments/m1-rep-3c"
FIELDS=24
WIDTH=FIELDS*3
MECH=16
OPS=("operand/Draw","operand/Energy","operand/HpLoss","operand/hit_count","usual_if_other_hand_card/exhaust_count")
# Columns 0..12 use REP-2 kind-local numeric fields. Never interpret @ or # as magnitudes.
def discrete(k,j):
    return (k==2 and 8<=j<=12 or k==6 and j in (3,4) or k==9 and j in (1,2)
            or k==10 and j==1 or k in (5,13,14,21,27) or k in (16,17) and j==0)

def semantics():
    source=json.loads((REPO/"experiments/m1-rep-3a/mechanisms.json").read_bytes())
    rows=[[None]*len(OPS)]
    for _,forms in sorted(source["owners"].items()):
        for sparse,_ in forms:
            f={source["vocab"][i]:v for i,v in sparse}
            rows.append([None if op not in f else f[op]/8 for op in OPS])
    return rows

def printed_exhaust_token():
    # REP-2 printed column 11 is exhausts. REP-3A emitted mix(1200+11, true).
    a=(1211*0x85ebca6b ^ 0x9e3779b9)&0xffffffff
    return 10000+(((a<<11)|(a>>21))&0xffffffff)%3980

def prepare(rec,forms,enhanced):
    """Split the frozen sparse adapter into identity, residual categories and numeric triples.

    A record is immutable. All token ranges here belong to EntityNetwork/prepare.rs.
    An absent optional operand stays unknown until a frozen form supplies it.
    """
    num=np.zeros((rec.n,FIELDS,3),dtype="float32")
    cats=[];weights=[];length=[];ident=[];start=0
    for i,end in enumerate(rec.ends):
        entity=i<rec.n
        if entity:
            k=int(rec.ids[start])-7000;ident.append(rec.ids[start+2]);v=num[i]
            if k==2:
                v[15:18,2]=1;v[23,2]=1
                if enhanced:
                    v[13:15,2]=1;v[18:23,2]=1
                    for j,value in enumerate(forms[rec.static[i]],18):
                        if value is not None:v[j]=[value,1,1]
        begin=len(cats)
        for pos in range(start,end):
            token=int(rec.ids[pos]);w=rec.weights[pos]
            if entity:
                if pos==start+2:continue
                if 7200<=token<7800:
                    j=(token-7200)%20
                    if k==2 and j in (3,4) and w<0:
                        cats.append(6800+(j-3)*8+min(7,int(-w*8)));weights.append(1);v[j,2]=1
                    else:v[j]=[w,1,1]
                    continue
                if 9000<=token<9600:
                    j=(token-9000)%20
                    if not discrete(k,j) and j<13:v[j,2]=1;continue
                if 8100<=token<=8102:
                    v[15+token-8100]=[w,1,1]
                    if token==8100:
                        v[23]=[float(rec.ids[pos+11]==printed_exhaust_token()),1,1]
                        if w<0:
                            v[15]=[0,0,1];cats.append(6816+min(7,int(-8*w)));weights.append(1)
                    continue
                if 13990<=token<=13993:
                    if enhanced:
                        j=13+(token-13990)//2
                        if token%2:v[j]=[w,1,1]
                    continue
                if token>=13990 and not enhanced:continue
            cats.append(token);weights.append(w)
        length.append(len(cats)-begin);start=end
    return (np.asarray(cats,dtype=np.int64),np.asarray(weights,dtype=np.float32),
            np.array(length,dtype=np.int64),np.array(ident,dtype=np.int64),num.reshape(rec.n,WIDTH))
