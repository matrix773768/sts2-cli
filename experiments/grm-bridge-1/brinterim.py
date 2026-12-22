"""Publish only the first 256 blocks of four assignments. Leave the rest of the roster untouched."""
from brbase import *
import brnatural
from brassay import fit_seen
def check():
 assert len(list((U/'natural').glob('*.gz')))==1024
 assert len(list((U/'accepted/natural').glob('*.gz')))==32
 assert sig(ids('natural')[:256])==lock('interim')['roster']
 assert len(list((U/'menuIn').glob('*.gz')))==480
 assert not (U/'fights/menu').exists()and not (U/'growthIn').exists()
def score():
 check()
 brnatural.X=X/'interim'
 brnatural.ids=lambda k:ids(k)[:256]
 brnatural.tab=lambda k,z:tab('256-'+k,z)
 brnatural.readouts('fit')
def training():
 print(len(fit_seen()))
if __name__=='__main__':
 with job():training()if sys.argv[1]=='training'else score()
