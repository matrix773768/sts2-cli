"""Regression checks for a missing card branch, competing alternatives and protected real terminals."""
from runtime import *
class Fake:
    def values(self,boards,deck):
        return [float(b["hp"]) for b in boards]
def main():
    root={"hp":10,"terminal":None}
    p=dict(approx=True,draw=1,bag=[2,1],shuffle=[0,0],top=0,retained=0,types=2,attempts=2,failed=1,transitions=6,
        groups=[dict(card="one",known=False,middle=1,discard=0,legal=1,outcomes=[[0,"native_next_c",{"hp":20}]]),
                dict(card="two",known=False,middle=1,discard=0,legal=1,outcomes=[[0,"card_reveal_or_choice",None]])],
        **{"pass":["native_next_c",{"hp":5}]})
    opts=[dict(end=y,actions=[i]) for i,y in enumerate([root,{"hp":11},{"hp":14,"terminal":True},{"hp":0,"terminal":True}])]
    q=dict(deck=[],c_menu=opts,approx_packets=[p,{"approx":True,"missing":"setup_reveal_or_choice","transitions":1},None,None])
    original=orjson.dumps(q)
    judge=Judge(Fake(),.5,True);selected=judge(q);r=judge.rows[0]
    assert r["probe"]==[15,11,14,0] and selected==2 and r["raw"]==[10,11,14,0]
    judge=Judge(Fake(),1);assert judge(q)==0
    assert orjson.dumps(q)==original
    write(OUT/"fallback-check.json",dict(failed_legal_branch_proxy=10,missing_candidate_proxy=11,partial_menu_retained=True,
        expected_max=15,real_win=14,real_death=0,raw_inputs_unmodified=True))
if __name__=="__main__":main()

