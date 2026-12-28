"""Matched native diagnostic. Pressure gate at the quote level."""
from window2 import *
def play(tag='v43',src='pressure43'):
    dev(tag,src,indices='0,128')
def verify(tag='v43',src='pressure43'):
    spec=get(src+'/study.json')
    for k in spec['keys']:
        old=get('window41/'+k+'-v0.gz');check=get(src+'/'+k+'-v0.gz')
        same(check,old)
    print('controls',len(spec['keys']))
    tab(src,'PRESSURE')
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
