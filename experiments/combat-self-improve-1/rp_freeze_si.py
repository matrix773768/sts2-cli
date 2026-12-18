"""Bind the predeclared panel to the last generation, without using dev scores."""
from rp_trip_si import *
def main():
    safe();cfg=read(Z/'lock.json');g=plan()['g'];chain=[]
    for h in range(1,g+1):
        p=path('main',h);v=path('dev',h)
        assert read(p/'gradient.json')['source']==pin(p/'learn.json')
        assert obj(v/'audit.json.gz')['source']==pin(v/'arena.json')
        chain.append([pin(p/'gradient.json'),pin(v/'audit.json.gz')])
    refs=versions('confirm')
    assert len(refs)==1+5*plan()['seeds']
    for ref in refs.values():open_pin(ref)
    print(put(Z/'freeze.json',dict(refs=refs,learned=chain,domains=pin(Z/'domain.json'),lock=pin(Z/'lock.json'),
             when=now().isoformat(),confirm=sig(ids()['confirm'][:plan()['confirm_donors']]),whole=sig(ids()['whole'][:plan()['whole_starts']]))))
if __name__=='__main__':main()
