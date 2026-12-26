from ctx import *
from trial import Probe,Roll,short,recipe
def smoke():
    lab=Probe();pl=Roll('v02');out=[]
    for (i,a),s in zip([(0,0),(4,4),(7,10),(19,22)],pool1('pilot')):
        r=short(lab,pl,seed(s,i,a),i,a,recipe('G6',i,a))
        out.append(r)
        print(i,a,r['work'],r['loss'],r['wall']/1e6,r['cpu']/1e6,flush=True)
    lab.close();pl.close()
    put1('smoke.gz',out)
if __name__=='__main__':smoke()
