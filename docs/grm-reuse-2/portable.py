"""Read-only link from the Git-compatible package to the byte-exact research seal."""
import json,base64,gzip,hashlib
from pathlib import Path
BASE=Path(__file__).resolve().parent
ORIGINAL='eb1611c074c9081f5591331159f0d50ec301e9952880bba4aba10fa8e3ead408'
def name(k):
 return 'sidepanels.py' if k=='aux.py' else k
def sha(b):return hashlib.sha256(b).hexdigest()
def verify(root=BASE):
 root=Path(root)
 prev={k:base64.b64decode(v) for k,v in json.loads(gzip.decompress((root/'original.json.gz').read_bytes())).items()}
 assert sha(prev['MANIFEST.json'])==json.loads(prev['SEAL.json'])['manifest']==ORIGINAL
 a=json.loads(prev['MANIFEST.json'])['local']
 assert len(a)==142 and set(prev)=={'MANIFEST.json','SEAL.json','readback.py','METHOD.md','REPRODUCE.md','.gitattributes'}
 for k,(n,h)in a.items():
  b=prev[k]if k in prev else (root/name(k)).read_bytes()
  assert len(b)==n and sha(b)==h,k
 for f in ['plan','freeze']:
  b=(root/(f+'.json')).read_bytes()
  assert sha(b)==(root/(f+'.sha256')).read_text().split()[0]
  for k,h in json.loads(b)['files'].items():
   assert sha((root/name(k)).read_bytes())==h,k
 print('Original manifest and frozen code PASS',len(a),ORIGINAL)
def models():
 from common import X,js,fh,path
 from solve import weights
 verify(X)
 frozen=js(X/'freeze.json')
 for k,h in frozen['trees'].items():assert h==fh(path('trees/train',k))
 return weights('train',frozen['selected'],7)
if __name__=='__main__':verify()
