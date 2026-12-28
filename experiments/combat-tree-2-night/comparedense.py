"""Isolate branch merging from the potion timing correction with the listener off."""
from chaos2 import *
def run():
    launch();data=[]
    key='35_5';g=enter48(grab(key));step=get('chain49/35_5-Leaf.gz')['steps'][3]
    s=list(step['s']);assert s[191]==1 and step['a']==82
    s[191]=0
    b=step['frame']['board'];v=g.bin(b['hand']),g.bin(b['top'])+sum(n*g.bit(c)for c,n in b['bag']),g.bin(b['discard'])
    # The response is only for post-action observation. Both isolated
    # processes first enumerate the entire exact distribution.
    proof=None
    for i,tag in enumerate(['v46','v45','v45','v46']):
        with observe(tag)as u:
            assert 82 in u.menu(g,s)
            t=now();got=u.call(g,'observed',s,82,*v);ns=now()-t
            assert got[0]!='full' and int(got[2])>0
            h=sha(raw(got))
            if not proof:proof=h
            assert proof==h
            row=dict(repetition=i,tag=tag,milliseconds=ns/1e6,matches=int(got[2]),den=int(got[1]),digest=h)
            print(row,flush=True);data.append(row)
    table('TRIPLES.csv',data)
if __name__=='__main__':run()
