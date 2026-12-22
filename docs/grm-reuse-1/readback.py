"""Optional, read-only post-seal cold replay from W/sts2-rep/docs/grm-reuse-1. No training or writes."""
from solve import *
def replay(tag,count):
 label,panel={'standard':('test','strong'),'weak':('test','weak'),'B':('deep','strong')}[tag]
 codecheck('submitted');codecheck('delivery');codecheck('freeze')
 deep=label=='deep';controls=None if deep else controllers()
 items=names(label);assert 0<=count<=len(items)
 index=js(X/'submitted.json')['hashes']
 for c in items[:count or None]:
  safety()
  ref=answer(c,panel);assert fh(ref)==index[c+'@'+panel]
  p,n=public(c,panel,label)
  compare(process(p,n,controls,deep),load(ref))
  print('equal',tag,c)
if __name__=='__main__':
 replay(sys.argv[1],int(sys.argv[2]))
