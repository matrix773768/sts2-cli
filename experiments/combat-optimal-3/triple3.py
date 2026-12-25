from reader3 import *
from play3 import one,host,Lab
def main():
    assert all(review(i,a).exists()and(OUT/f'witness/{cell(i,a)}.gz').is_file()for i,a in cases())
    for a in [29,30,31]:
        if not file(0,a).exists():generate(0,a)
    print('triples',now(),flush=True)
    lab=Lab();host.boot(K/'hosts/triples')
    for j,(s,i,k,h)in enumerate(read(K/'design.json')['pairs']):
        if i!=0:continue
        for a in [29,30,31]:
            f=K/f'pairs/0/{s}-{a}.gz'
            if not f.exists():put(f,one(lab,s,k,i,a,j+a))
    lab.close()
if __name__=='__main__':main()
