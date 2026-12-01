"""Check the actual B2 prepared fields, role bindings, and native first transitions."""
from run import *
from collections import Counter
import math,re
MISSING=-2147483648

def numeric(node,idx,raw):
    assert node[6][idx]==raw
    scaled=raw/8 if abs(raw)<=32 else math.copysign(4+math.log(abs(raw)/32),raw)
    value,present,applicable=node[8][3*idx:3*idx+3]
    assert abs(value-scaled)<1e-5 and present==applicable==1

def check():
    roots=read(HERE/"roots.json")["actions"]
    inp={r["id"]:r for r in rows("prepared-inputs")}
    trans={(r["id"],r["action"]):r for r in rows("mechanism-transitions")}
    detail=[];counts=Counter()
    for root in roots:
        rid=root["id"];a,b=[trans[rid,i] for i in root["ids"]]
        assert a["initial"]==b["initial"]
        before=a["initial"];run=before["run"];board=before["board"];entities=inp[rid]["entities"]
        roles=inp[rid]["roles"]
        assert [p[2] for p in roles]==root["physical"]
        assert [before["menu"][p[2]] for p in roles]==root["menu"]
        for k,field in enumerate(("floor","act","hp","max_hp","gold","belt_capacity")):numeric(entities[0],k,run[field])
        if board:
            player=next(e for e in entities if e[1]==1)
            for k,field in ((0,"hp"),(1,"max_hp"),(8,"gold")):numeric(player,k,board[field])
        counts["run_numeric_checked"]+=1
        counts["combat_player_checked"]+=bool(board)
        cat=root["category"];aa,bb=root["ids"]
        x,y=[roles[root["physical"].index(i)][0] for i in (aa,bb)]
        src=entities[x];first,second=a["events"][0],b["events"][0]
        assert [first[1],second[1]]==root["labels"]
        info={}
        if cat=="gold":
            assert x==y and src[1]==17 and src[5]=="Gold"
            amt=int(dict(run["rewards"])[src[3]].split("/")[1]);numeric(src,1,amt)
            different=[k for k in a["after"]["run"] if a["after"]["run"][k]!=b["after"]["run"][k]]
            assert a["after"]["board"]==b["after"]["board"]
            info=dict(nominal=amt,gold_gain_vs_skip=a["gold"]-b["gold"],post_run_difference=different,
                same_following_menu=a["after"]["menu"]==b["after"]["menu"])
        elif cat=="rest":
            assert (src[1],entities[y][1])==(20,20)
            assert "Smith" in src[5] and entities[y][5]=="Rest"
            info=dict(missing_hp=root["max_hp"]-root["hp"],rest_hp_gain=second[3],smith_menu=a["after"]["menu"])
        elif cat=="card":
            assert src[1:3]==[2,24] and src[5]==run["card_reward"][src[3]][0] and y==MISSING
            info=dict(card=src[5],deck_changes=first[4],skip_deck_changes=second[4])
        elif cat=="blood":
            assert src[1]==5 and src[5]=="BloodPotion" and src[3]==int(re.search(r"(?:potion_slot: )(\d+)",first[1])[1])
            assert "BloodPotion" in first[5] and first[5]["BloodPotion"]==-1
            info=dict(missing_hp=root["max_hp"]-root["hp"],realized_heal=first[3],held_action=second[1],held_hp_delta=second[3])
        elif cat=="shop":
            stock=run["shop"]
            for e in entities:
                if e[1]==19:numeric(e,0,stock[{28:"cards",29:"relics",30:"potions"}[e[2]]][e[3]][1]);counts["product_prices_checked"]+=1
                if e[1]==18:numeric(e,0,stock["removal_cost"])
            product=entities[src[4]] if src[1]==2 else src
            assert product[1]==19 and y==MISSING
            price=product[6][0]
            info=dict(item=src[5],price=price,realized_net_gold=first[2],leave_net_gold=second[2],
                      source_entity=x,price_entity=product[0])
        ix=root["physical"].index(root["chosen"])
        detail.append(dict(id=rid,seed=root["seed"],decision=root["t"]+1,category=cat,menu=root["menu"],physical=root["physical"],
            chosen=root["menu"][ix],actions=root["labels"],probabilities=root["behavior"],B_run_value=root["critic"],before_hp=root["hp"],
            before_max=root["max_hp"],before_gold=root["gold"],roles=[x,y],transition=[first,second],evidence=info))
    save(HERE/"mechanisms.json",dict(checks=counts,roots=detail))
if __name__=="__main__":check()
