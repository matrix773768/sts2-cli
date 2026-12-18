"""Lossless random access index for immutable original pre-room prefixes and public roots."""
from bank import *
import zlib
def index(j):
    safe();p=stock()['refs'][j];blob=bytearray();entries=[]
    for r in load(p):
        item=zlib.compress(packed(r),1);entries.append([len(blob),len(item),hashlib.sha256(item).hexdigest()]);blob.extend(item)
    path=Z/'by-id'/f'{j:03}.bin'
    path.parent.mkdir(parents=True,exist_ok=True)
    if not path.exists():
        tmp=path.with_suffix('.stage')
        with tmp.open('xb') as f:f.write(blob);f.flush();os.fsync(f.fileno())
        tmp.rename(path)
    assert path.read_bytes()==blob
    return [pin(path),entries]
def main():
    safe()
    with ProcessPoolExecutor(4,initializer=gc.disable) as pool:
        idx=list(pool.map(index,range(len(stock()['refs']))))
    print(put(Z/'offset.json',dict(parts=idx,source=pin(Z/'stock.json'))))
if __name__=='__main__':main()
