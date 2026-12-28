"""TREE-4 isolated slot. All ancestor data stays read-only."""
import sys,os
from pathlib import Path
HOME=Path(__file__).resolve().parent
V=HOME.parent/'combat-nnue-5'
sys.path.insert(1,str(V))
import env5
from env5 import *
HOME=Path(__file__).resolve().parent
B=LOG/'combat-nnue-5/run01'
H=LOG/'combat-tree-3/run01'
SRC=B/'math/net3'
OUT=LOG/'combat-tree-4'/os.environ.get('TREE4_RUN','run01')
assert __debug__ and OUT.resolve().parent==LOG/'combat-tree-4'
KIT=OUT/'kit'
sys.path.insert(1,str(KIT))
DOC=ROOT/'docs/combat-tree-4'if OUT.name=='run01'else OUT/'tables'
BASE='1ec238676649d24f13939ffd6157052d8df2cf94'
env5.OUT=OUT;env5.DOC=DOC
os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
def model(a):
    return B/f'weights/a{a}/model.bin'
def pins():
    check_v2()
    assert digest(B/'closed.json')=='998fa0c7ab3f0fdfb63d7ce61419c3ee26f5af82f26f915d09c22950c688bc52'
    assert digest(H/'closed.json')=='468a0132a73211ffc1bbee7dc2a9543c258909d5143cc3c87a62ed77475a8608'
    assert digest(model(51))=='dcb4ee1df66ff52036f5da38dc612e3c143b183394d76f27003e7e2cc1a40806'
    assert digest(model(173))=='278dc85a994b8e2f8adead906d50554b9850b094b81425141128dcdb656d0d07'
    assert digest(SRC/'serve.exe')=='93512788325fcbae9d858a88f8df40f82e0ba6d6cbbad54f12f45828f6f05371'
    assert digest(Z/'v35p/full.exe')=='7620812403e594459e7af61d27b21daffb38f3b226e3f437b272463fa0f243f4'
    for row in (KIT/'SHA256SUMS').read_text().splitlines():
        h,n=row.split();assert digest(KIT/n)==h
def start(f):
    import zipfile
    guard()
    assert digest(f)=='0befe57eec38441a0e41a0818c730282e6b0fb5c83994631c00bd68fa57da0f2'
    with zipfile.ZipFile(f)as z:
        for n in z.namelist():
            assert Path(n).name==n
            save(KIT/n,z.read(n))
    pins()
    assert subprocess.check_output(['git','rev-parse','HEAD']).decode().strip()==BASE
    print(save('start.json',dict(time=now(),base=BASE,free=watch(),kit=digest(f),versions=[digest(q)for q in [G1,model(51),model(173),SRC/'serve.exe',Z/'v35p/full.exe',H/'closed.json',B/'closed.json']])))
if __name__=='__main__':start(Path(sys.argv[1]))
