"""Diagnose the out-of-scope DEV failure without admitting these fights."""
from host10 import *
from plan8 import sample
if __name__=='__main__':
    dev=cohort('dev',192)
    with closing(math8.E58()) as h:
        for j in (39,44,109):
            key=f'incidents/math-1Elite-{j}.gz'
            if not (OUT/key).exists():save(key,orjson.dumps(h.quote(sample('dev',*dev['1Elite'][j])[0])))
            z=get(key)
            info(j,z.get('pass_to_native'),str(z.get('off',''))[:70],len(z.get('quotes',[])),str(z.get('error',''))[-250:])
