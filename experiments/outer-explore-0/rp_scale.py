from outer import *
def main():
    safe()
    path=Z/'pilot/tapes.json';info=read(path);reg=obj(Z/'register.json.gz')
    pilot=[fast(ref) for ref in info['refs']];records=[v for block in pilot for v in block['rows']]
    assert [r['seed'] for r in records]==reg['pilot'] and all('failure' not in r for r in records)
    per=sum(b['wall'] for b in pilot)/64
    n=len(reg['ordered']);wall=2.5*per*n/6+720
    estimate=info['bytes']/64*n*3+3000000000
    assert free()-estimate>107000000000 and (STOP-now()).total_seconds()>wall
    print(put(Z/'scale.json',dict(n=n,hash=reg['manifest'],timestamp=now().isoformat(),pilot=pin(path),
         per_worker_s=per,wall_bound=wall,bytes_bound=estimate,free=free(),bootstrap=26121840,
         plan='All sent train starts, SHA256(sorted JSON of [OE0-run-v1, integer seed]). Pilot repeated on main. Include certified partial exposure only in separate tables.',
         primary='First autonomous pure 3+skip battle reward, one per target and ancestor, target currently absent. Projected single named addition or skip, no other actions. Supplement includes auxiliary buttons, shops, events and nonstandard menus separately.',
         priority=['unresolved','completed','held_then_declined','separate_legal','exclusive','inaccessible','one_visible','neither'],
         source={n:sha(CE/n) for n in ('rp_register.py','world.rs','rp_tapes.py','rp_scale.py')})),wall,estimate)
if __name__=='__main__':main()
