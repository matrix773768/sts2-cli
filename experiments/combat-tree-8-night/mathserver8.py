"""Keep all legacy bindings in a child interpreter when P2 owns the outer session."""
from math8 import *
if __name__=='__main__':
    with closing(E58())as h:
        out=sys.stdout.buffer
        out.write(orjson.dumps(h.assets)+b'\n');out.flush()
        for line in sys.stdin.buffer:
            x=orjson.loads(line);assert set(x)=={'seed','prefix'}
            v=h.quote(x)
            out.write(orjson.dumps(v)+b'\n');out.flush()
