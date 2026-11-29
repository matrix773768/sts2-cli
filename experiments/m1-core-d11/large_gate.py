"""Optional capacity extension decided from development data before confirmation."""
from budget import cost
from common import *

def main():
    used,stages,fits=cost()
    assert "extension-time" in stages
    def rows(w,n):return [r for r in fits if (r["width"],r["n"],r["mode"],r["epochs"])==(w,n,"both",8)]
    def dev(w,n):
        rs=rows(w,n);assert len(rs)==2
        return sum(r["curves"][-1][1] for r in rs)/2
    delta=dev(800,25000)-dev(384,25000);gain=dev(128,100000)-dev(384,100000)
    remaining=3*sum(r["seconds"] for w in [128,384] for r in rows(w,100000))
    large=4*sum(r["seconds"] for r in rows(800,25000))
    projected=used+1.5*(remaining+large)/60
    save(E/"capacity-decision.json",dict(large_minus_medium_25k=delta,small_minus_medium_100k=gain,
         projected_upper_min=projected,approved=delta<.05 and gain>.01 and projected<165,
         scope="secondary 100k Large only; unchanged data, initialization and 8-epoch budget"))
if __name__=="__main__":main()
