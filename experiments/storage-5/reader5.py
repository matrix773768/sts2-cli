"""Bounded adapters for newline JSON and MATH-2 P logs. Validate before publication."""
import gzip,hashlib,json,sys
from pathlib import Path
M=1024**2
def checked(data,depth=64,tokens=350000):
    # Reject adversarial nesting or excessive containers before Python allocations.
    level=0;quoted=False;esc=False
    for b in data:
        if quoted:
            if esc:esc=False
            elif b==92:esc=True
            elif b==34:quoted=False
        elif b==34:quoted=True
        elif b in (123,91):
            level+=1;tokens-=1
            if level>depth:raise ValueError('nesting')
        elif b in (125,93):
            level-=1
            if level<0:raise ValueError('unbalanced')
        elif b==44:tokens-=1
        if tokens<0:raise ValueError('token budget')
    if level or quoted:raise ValueError('incomplete JSON')
    return json.loads(data)
def records(fp,compressed,layout='p',unit=8*M,total=512*M,ratio=100,count=2000):
    if not 0<compressed<=64*M:raise ValueError('input size')
    maximum=min(total,compressed*ratio)
    remaining=maximum
    with gzip.GzipFile(fileobj=fp)as stream:
        if layout=='jsonl':
            while line:=stream.readline(min(remaining,unit)+1):
                if len(line)>min(remaining,unit) or not count:raise ValueError('line budget')
                count-=1;remaining-=len(line);yield checked(line)
            return
        if layout!='p':raise ValueError('layout')
        start=b'{"logs":[';sep=b'},{"arm":"P",'
        if stream.read(len(start))!=start:raise ValueError('header')
        buf=b'';remaining-=len(start)
        if remaining<0:raise ValueError('expansion')
        while block:=stream.read(min(65536,remaining+1)):
            remaining-=len(block)
            if remaining<0:raise ValueError('expansion')
            buf+=block
            while (at:=buf.find(sep))>=0:
                if at+1>unit or count<=1:raise ValueError('record budget')
                yield checked(buf[:at+1])
                count-=1;buf=buf[at+2:]
            if len(buf)>unit:raise ValueError('record budget')
        tail=checked(start+buf)
        if len(tail['logs'])!=1 or count<1:raise ValueError('trailer')
        yield tail['logs'][0]
def summarize(source,expected):
    sh=hashlib.sha256()
    with source.open('rb')as f:
        while part:=f.read(512*1024):
            sh.update(part)
            if f.tell()>64*M:raise ValueError('oversize')
        if sh.hexdigest()!=expected:raise ValueError('wrong digest')
        length=f.tell();f.seek(0)
        result=dict(count=0,loss=0,steps=0,cpu=0,sha256=expected)
        trace=hashlib.sha256()
        for row in records(f,length):
            if row['arm']!='P' or row['steps']!=len(row['row']['tape']):raise ValueError('wrong record')
            result['count']+=1
            for key in ('loss','steps','cpu'):result[key]+=row[key]
            trace.update(bytes.fromhex(row['fingerprint']))
        result['trace']=trace.hexdigest()
    return result
if __name__=='__main__':
    if sys.stdin.buffer.readline(4)!=b'GO\n':raise SystemExit(2)
    print(json.dumps(summarize(Path(sys.argv[1]),sys.argv[2])))
