"""Optional read-only audit with local certificates and binaries."""
from reader2 import *
from review2 import check
def run():
    data=check()
    assert data==read(K/'review-final.json')
    z=Reverse()
    for i,a in cases():
        record=read(review(i,a))
        r=verify(i,a,z)
        for k in ('sha','witness','reveals','t'):assert r[k]==record[k]
        assert r['reader']['v']==record['reader']['v']
        print(cell(i,a),r['witness'],flush=True)
    z.close()
if __name__=='__main__':run()
