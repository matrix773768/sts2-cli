"""Independent slow readers. Ignore unsealed shards and leave the game worker pool alone."""
from bv import *
import cache8,catalog8
def main(phase,stop,extra='once'):
    assert phase in ['training','dev']
    with mutex('encode-'+phase),mutex('catalog-'+phase):
        while elapsed()<int(stop):
            safe()
            for p in cache8.complete(phase):
                i=int(p.stem)
                catalog8.inspect(phase,i,phase=='training')
                cache8.prepare(phase,i)
            if extra=='once' or (U/'cache'/f'{phase}.complete').exists():break
            assert extra=='watch'
            time.sleep(40)
if __name__=='__main__':run(main)
