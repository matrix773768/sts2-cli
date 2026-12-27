"""Standalone comparison page. Only light tables enter this report."""
from env4 import *
def render():
    def rows(name):
        with (DOC/(name+'.csv')).open(encoding='utf8') as f:return list(csv.DictReader(f))
    data={k:rows(k) for k in ['COSTS','PAIRED','AVERAGES','NATIVE_PAIRS','NATIVE_AVG','HANDOFF','VOTES','QUALITY']}
    source=(HOME/'view.html').read_text('utf8')
    assert source.count('/*__RESULTS__*/')==1
    save(DOC/'INDEX.html',source.replace('/*__RESULTS__*/',json.dumps(data,ensure_ascii=False).replace('</','<\\/')).encode())
if __name__=='__main__':render()
