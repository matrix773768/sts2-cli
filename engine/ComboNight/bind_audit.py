from wire import *
from collections import Counter
def main():
    out={}
    for split,n in [("train",1152),("dev",32)]:
        duplicates=[];nf=0;worlds=0
        for p in sorted((ASSET/"trajectories/rep12a-v1"/split).glob("*.gz"))[:n]:
            for w in load(p):
                fs=w["settled"];rooms=Counter(f["floor"] for f in fs)
                if any(v>1 for v in rooms.values()):duplicates.append([w["world"],dict(rooms)])
                worlds+=1;nf+=len(fs)
        out[split]=dict(duplicate_floors=duplicates,worlds=worlds,fights=nf)
    write(OUT/"historical-fight-binding.json",out)
if __name__=="__main__":main()
