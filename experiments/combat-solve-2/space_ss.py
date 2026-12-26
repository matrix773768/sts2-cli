from ctxss import *
def summarize():
    entries=[];mins=[]
    for f in sorted((Zss/'monitor').glob('*.jsonl')):
        config,*events=map(json.loads,f.read_text().splitlines())
        assert all(e['decision']=='GO' and not e['breach'] for e in events)and events[-1]['phase']=='end'
        mins.extend(events[-1]['minutes'].values())
        entries.append(dict(job=config['args'],wall=events[-1]['snapshot']['at']-events[0]['snapshot']['at'],peak=events[-1]['snapshot']['job']['peak']))
    data=dict(start=json.loads(sorted((Zss/'monitor').glob('*.jsonl'))[0].read_text().splitlines()[1])['snapshot'],
        max_event_log_gap=max(b['snapshot']['at']-a['snapshot']['at'] for p in (Zss/'monitor').glob('*.jsonl')for events in [list(map(json.loads,p.read_text().splitlines()[1:]))]for a,b in zip(events,events[1:])),
        jobs=len(entries),free=min(m['free']['C:']for m in mins),ram=min(m['ram']for m in mins),
        commit=max(m['commit']for m in mins),tree=max(v['peak']for v in entries),at=now(),bytes_so_far=sum(v.stat().st_size for v in Zss.rglob('*')if v.is_file()))
    print(data);putss(Dss/'RESOURCES.json',dict(data,runs=entries,last=gate()))
if __name__=='__main__':summarize()
