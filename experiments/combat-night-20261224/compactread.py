"""Reader adapter for the immutable standard gzip table. Bound the number of live
decoded FULL receipts to one group member at a time, including on resume."""
from nbase import *
import panelcheck as check
import zlib
original=check.begin
class Items:
    def __init__(self,b,head,tail):
        assert b[head:head+9]==b'{"info":{' and b[tail-1:tail]==b'}'
        self.data=b
        offsets=[head]
        while True:
            loc=b.find(b'},{"info":{',offsets[-1],tail)
            if loc<0:break
            offsets.append(loc+2)
        self.ranges=list(zip(offsets,[x-1 for x in offsets[1:]]+[tail]))
    def __len__(self):return len(self.ranges)
    def __iter__(self):
        for x,y in self.ranges:
            v=orjson.loads(memoryview(self.data)[x:y]);assert set(v)=={'info','ticket'}
            yield v
            del v
def lazy(file):
    p=Path(file)
    if p.parent.parent.name!='receipts' or p.suffix!='.gz':return read(p)
    # Isolated canonical one-member gzip; reject malformed or modified framing.
    stream=zlib.decompressobj(31)
    b=stream.decompress(p.read_bytes())+stream.flush()
    assert stream.eof and not stream.unused_data and not stream.unconsumed_tail
    start=b.index(b',"items":[{"info":{')+len(b',"items":[')
    end=b.rindex(b'],"master":')
    d=orjson.loads(b[:start]+b[end:])
    assert set(d)=={'master','inputs','items','service','slot','source'}and not d['items']
    d['items']=Items(b,start,end)
    return d
def setup(p):
    check.read=lazy
    original(p)
def install():
    check.begin=setup
def test(tag):
    items=0
    for f in sorted((T/'fixed'/tag/'receipts').glob('*/*.gz'),key=lambda f:f.stat().st_size)[:5]:
        b=lazy(f);b['items']=list(b['items'])
        assert raw(b)==gzip.decompress(f.read_bytes())
        items+=len(b['items'])
    print(tag,'all fields agree',items)
def verify(tag,n=4):
    install()
    check.verify(T/'fixed'/tag,n)
if __name__=='__main__':
    if sys.argv[1]=='test':test(sys.argv[2])
    else:verify(sys.argv[1],int(sys.argv[2]))
