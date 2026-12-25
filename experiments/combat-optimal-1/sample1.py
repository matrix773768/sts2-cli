from audit import *
def stream(label,i):
    for j in range(200000):
        yield (int(sha(f'OPT1-v1/{label}/{i}/{j}'.encode())[:8],16)%2**29)*8+i
def make(path):
    lab=Lab();seen=set()
    split={}
    for label in ['paired','native','opening','speed']:
        out=[]
        for i in range(8 if label in ['paired','native']else 7 if label=='speed'else 1):
            d={ident(g)for g,p in roots(i)}
            if label=='paired'and i==7:items={'any':128}
            elif label=='speed':items={'any':4}
            elif label=='opening':items={k+hands(h):1 for k in d for h,b,m in draws(BASE)[0]}
            else:items={k:1 if label=='native'else math.ceil(120/len(d))for k in d}
            for s in stream(label,i):
                if s in seen:continue
                seen.add(s)
                f=lab.start(s);g=opening(f)
                k=ident(g);assert k in d,(s,k)
                h=counts(f['board']['hand']);y=k+hands(h)if label=='opening'else 'any'if 'any'in items else k
                if items.get(y,0)>0:
                    out.append((s,k,hands(h),sha(raw(f))))
                    items[y]-=1
                    if not any(items.values()):break
            assert not any(items.values()),items
            print(label,i,len(out),len(seen),flush=True)
        split[label]=out
        put(path/(label+'.json'),out)
    lab.close()
if __name__=='__main__':make(K/'design')
