"""Read-only independent replay of the frozen primary long tables."""
from pathlib import Path
from fractions import Fraction
import gzip,sys,json,csv,hashlib
from kit.check_pairs import score
root=Path(__file__).resolve().parent
outer=root.parent/'sts2-assets/experiment-logs/grm-5/main'
def check():
 with (root/'tables/main.csv').open(encoding='utf-8-sig')as f:main=list(csv.DictReader(f))
 for arm in ('DV','DH','CV','CH','NV','NH'):
  folder=outer/'long'/arm/'main';stem='b0'if arm[0]=='N'else 'b64'
  j=json.loads((folder/(stem+'.json')).read_bytes())
  with gzip.open(folder/(stem+'.jsonl.gz'),'rt',encoding='utf8')as f:rows=[json.loads(s)for s in f]
  r=score(j,rows);t=next(v for v in main if v['arm']==arm and v['panel']=='K'+str(j['budget']))
  assert abs(float(t['all4'])-r['all4_lo'])<1.e-12 and r['all4_lo']==r['all4_hi']
  assert r['n_rows']==57344 and int(t['good4'])==round(r['all4_lo']*14336)
  print(arm,t['good4'],r['all4_lo'],r['change_lo'],r['stable_lo'])
if __name__=='__main__':check()
