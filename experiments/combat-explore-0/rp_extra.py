"""Separate coverage diagnostics, fixed without reading any main fork outcomes."""
from cards import *
def main():
    safe()
    src=Z/'main/allocation.json';fixed=read(src);seen={r['seed'] for r in fixed['roots']}
    raw=fast(fixed['opportunities']);pool=defaultdict(list)
    for f in raw:
        if f['seed'] in seen:continue
        options=[r for r in f['opportunities'][W] if r.get('window')=='first' and r['direction']=='forward']
        if not options:continue
        d0=fast(f['trace']);a=fast(d0['world'])['a'][W]
        by={q['step']:q for q in a['world']['search_log']}
        for r in options:
            c=tuple(r['card']);g=r['tags'][0];reason=r['reason']
            t=r['step'];v=by[t];row=d0['rows'][W][t]
            rec=dict(id=r['rank'][:16],seed=f['seed'],j=f['j'],trace=f['trace'],group=g,**r)
            if g=='control' and r['dual'] and r['deploy']!=None and not r['used']:
                o=v['options'];s=v['scores'];i=r['deploy'];u=o[i]['actions']
                slots=[k for k,q in enumerate(o) if any(tuple(b[1:])==c for b in row['paths'][k]) and
                       (not q['end'].get('terminal') or q['end']['hp']>0)]
                if not slots:continue
                k=max(slots,key=s.__getitem__);y=o[k]['actions']
                # Only the last play may differ. Require exactly one basic play vs a basic play or stopping.
                if any(o[l]['end'].get('terminal') for l in (i,k)):continue
                p=row['paths'][i];q=row['paths'][k]
                if not q or tuple(q[-1][1:])!=c or q[-1][0]!=len(y)-2:continue
                basic=bool(p and p[-1][1] in CTRL and p[-1][0]==len(u)-2 and p[:-1]==q[:-1] and u[:-2]==y[:-2])
                if not basic and not (p==q[:-1] and u[:-1]==y[:-2]):continue
                rec.update(current=u,alternative=y,alt=k,window='menu',delta_hat=s[k]-s[i],reason='basic_menu')
            elif g=='draw' and reason=='barrier' and not r['option']:
                if not any(not p['prefix'] and p['reveal_action']==r['alternative'][0] for p in v['prefixes']):continue
                rec.update(reason='draw_reveal')
            elif g=='power' and not r['appears'] and not r['option']:
                rec.update(reason='power_barrier' if r['barrier'] else 'power_missing')
            else:continue
            pool[rec['reason']].append(rec)
    roots=[];quota=dict(power_missing=12,power_barrier=12,draw_reveal=32,basic_menu=24)
    for reason,n in quota.items():
        for r in sorted(pool[reason],key=lambda r:r['rank']):
            if r['seed'] not in seen:
                roots.append(r);seen.add(r['seed']);n-=1
                if not n:break
    print(Counter(r['reason'] for r in roots),flush=True)
    print(stable(Z/'extra/allocation.json',dict(roots=roots,primary=pin(src),quota=quota,code=sha(Path(__file__)))))
if __name__=='__main__':main()
