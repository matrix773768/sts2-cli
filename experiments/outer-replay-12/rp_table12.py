"""Publish deterministic small tables. Private paths, raw receipts, optimizer states and logs stay local."""
from domain12 import *
from rp_register7 import fast
from collections import Counter,defaultdict
from pathlib import Path
import csv,io,gzip,json,math
import numpy as np
RES=HERE/'results'
def publish(name,blob):
    path=RES/name
    if path.exists():
        assert path.read_bytes()==blob,path
        return
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix('.'+str(time.time_ns())+'.stage')
    with temp.open('xb') as f:
        f.write(blob);f.flush();os.fsync(f.fileno())
    temp.rename(path)
def dumps(x):
    # Permit integer world keys in nested dictionaries. No NaN or native paths.
    return json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':'),
         default=lambda v:v.item() if isinstance(v,np.generic) else v.tolist()).encode('utf8')
def emit(name,x):
    blob=dumps(x)+b'\n'
    assert b'Users\\\\' not in blob and b'C:/' not in blob
    publish(name,gzip.compress(blob,compresslevel=6,mtime=0) if name.endswith('.gz') else blob)
def table(name,rows):
    assert rows
    out=io.StringIO(newline='')
    fields=list(dict.fromkeys(k for x in rows for k in x))
    w=csv.DictWriter(out,fields,lineterminator='\n')
    w.writeheader()
    for r in rows:
        w.writerow({k:dumps(v).decode('utf8') if type(v) in (list,tuple,dict,Counter) else v for k,v in r.items()})
    blob=out.getvalue().encode('utf8')
    assert b'Users\\\\' not in blob and b'C:/' not in blob
    publish(name,blob)
def array(name,x):
    data=io.BytesIO()
    np.savez_compressed(data,**x)
    publish(name,data.getvalue())
