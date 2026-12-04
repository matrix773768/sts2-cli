"""Verify recorded hashes and archive computation without counting nested jobs twice."""

import sys
import time
from collections import Counter

from contract import ASSET, END, OUT, RAW, REPO, START, WEIGHTS, bindings, read, sha, write


def pinned_fields(value):
    if isinstance(value, dict):
        if 'path' in value and 'sha256' in value and ('bytes' in value or 'size' in value):
            yield value
        for child in value.values():
            yield from pinned_fields(child)
    if isinstance(value, list):
        for child in value:
            yield from pinned_fields(child)


def verify_assets(ledgers):
    pending = [(p.name, pin) for p, obj in ledgers.items() for pin in pinned_fields(obj)]
    checked = {}
    while pending:
        owner, pin = pending.pop()
        filename = (ASSET / pin['path']).resolve()
        name = filename.relative_to(ASSET.resolve()).as_posix()
        current = checked.get(name)
        if not current:
            current = bindings(filename)
            checked[name] = current
            if filename.is_relative_to(RAW / 'indices') and filename.suffix in ('.json', '.gz'):
                pending.extend((name, p) for p in pinned_fields(read(filename)))
        assert current['sha256'] == pin['sha256'], (owner, name, 'digest changed')
        assert current['bytes'] == pin.get('bytes', pin.get('size')), (owner, name, 'length changed')

    # Include partial-stage shards, all fixed-step checkpoints and logs even when a
    # quota or gate stopped a run before it could publish an index.
    for directory in (RAW, WEIGHTS):
        for filename in sorted(directory.rglob('*')):
            if filename.is_file():
                name = filename.relative_to(ASSET).as_posix()
                if name not in checked:
                    checked[name] = bindings(filename)
    return [checked[name] for name in sorted(checked)]


def compute(ledgers, final):
    receipts = [row for row in ledgers.values() if isinstance(row, dict) and
                {'phase', 'args', 'drained', 'sensors', 'remaining'} <= row.keys()]
    receipts.sort(key=lambda p: p['start'])
    counters = Counter(p['phase'] for p in receipts)
    sensors = [r for p in receipts for r in p['sensors']]
    if final:
        assert counters['campaign'] == 1
        assert all(p['drained'] and p['remaining'] == 0 for p in receipts)
        assert not list(OUT.glob('live-*.json'))
        assert max(p['end'] for p in receipts) <= END
    campaign = next((p for p in receipts if p['phase'] == 'campaign'), None)
    inside = {p['log'] for p in receipts if p['phase'] != 'campaign' and campaign and
              p['start'] >= campaign['start'] and p['end'] <= campaign['end'] and
              (p['phase'], tuple(p['args'])) in {
                  (command['command'][0], tuple(map(str, command['command'][1:])))
                  for command in ledgers[OUT / 'campaign-state.json'].get('commands', [])}}
    groups = [p for p in receipts if p['log'] not in inside]
    return dict(
        clock=dict(start=START, hard_end=END, recorded_at=time.time()),
        phase_counts=dict(counters), phases=[dict(p, inside_campaign=p['log'] in inside) for p in receipts],
        total_job_cpu_seconds=sum(p['cpu'] for p in groups),
        accounting='The campaign parent includes its nested jobs; CPU totals count outer groups only. Wall is elapsed, not summed.',
        elapsed_research_wall_seconds=max((p['end'] for p in receipts), default=START) - START,
        drained=all(p['drained'] for p in receipts), root_groups=len(groups),
        minimum_sampled_free_memory_mb=min((s['ram_mb'] for s in sensors if 'ram_mb' in s), default=None),
        minimum_sampled_free_disk_mb=min((s['disk_mb'] for s in sensors if 'disk_mb' in s), default=None),
        sample_gpu_peak_pct=max((g['utilization_pct'] for s in sensors for g in s.get('gpus', [])
                                  if g.get('utilization_pct') is not None), default=None),
        nonzero=[{k:p[k] for k in ('phase','args','exit','forced','log')} for p in receipts if p['exit'] != 0],
        final=final)


def partitions(ledgers):
    contract=ledgers[OUT/'protocol.json']
    forbidden=contract['forbidden']
    intervals=sorted((seed,seed+count,name) for name,(seed,count) in contract['splits'].items())
    for start,end,name in intervals:
        assert start<end<=2**32 and all(end<=a or start>=b for a,b in forbidden),name
    for (a,b,first),(c,d,second) in zip(intervals,intervals[1:]):
        assert b<=c,(first,second)
    ledger_totals={}
    skill_ranges={'r':{},'v':{}}
    for path,row in ledgers.items():
        if path.name.startswith('entry-'):
            seed,limit=contract['splits'][row['split']]
            files=[int(pin['path'].split('/')[-1].split('.')[0]) for pin in row['sources']]
            assert row['count']<=limit and set(files)==set(range(seed,seed+row['count'],8)),path
            ledger_totals[path.name]=dict(worlds=row['count'],settled_battles=row['fights'],status=row['status'])
        elif path.name.startswith(('v-v_train-','v-v_dev-')):
            seed,limit=contract['splits'][row['split']]
            assert [f['first'] for f in row['files']]==list(range(seed,seed+8*len(row['files']),8)),path
            assert row['counts']['worlds']<=limit,path
            ledger_totals[path.name]=row['counts']
            if row['split']=='v_train':
                skill_ranges['v'][row['target']]=[x['data'] for x in row['files']]
        elif path.name.startswith('r-label-r_train-'):
            shard_index=read(ASSET/row['index']['path'])
            assert shard_index['teacher']==row['engine']=='A32' and shard_index['split']=='r_train',path
            skill_ranges['r'][row['root_limit']]=shard_index['files']
    milestones={}
    for label,by_size in skill_ranges.items():
        series=sorted(by_size)
        for small,large in zip(series,series[1:]):
            count=len(by_size[small]); assert by_size[small]==by_size[large][:count],(label,small,large)
        milestones[label]={n:len(by_size[n]) for n in series}
    return dict(disjoint=True,open_sources=ledger_totals,intervals=intervals,prior_sealed=forbidden,nested_shards=milestones)


def main(final=False):
    generated={'asset-index.json.gz', 'compute-ledger.json.gz', 'archive.json','source-audit.json'}
    ledgers={p: read(p) for p in sorted(OUT.glob('*.json')) if p.name not in generated and not p.name.startswith('live-')}
    assets=verify_assets(ledgers)
    stats=compute(ledgers, final)
    write(OUT/'source-audit.json',partitions(ledgers))
    write(OUT/'asset-index.json.gz', dict(assets=assets, count=len(assets), total_bytes=sum(x['bytes'] for x in assets)))
    write(OUT/'compute-ledger.json.gz', stats)
    write(OUT/'archive.json', dict(count=len(assets), final=final, drained=stats['drained'], checked=time.time(),
        ledgers={p.relative_to(REPO).as_posix():sha(p) for p in ledgers},
        indices={p:sha(OUT/p) for p in ('asset-index.json.gz','compute-ledger.json.gz','source-audit.json')}))
    print({k: stats[k] for k in ('phase_counts','total_job_cpu_seconds','elapsed_research_wall_seconds','drained','nonzero')})


if __name__ == '__main__':
    main(final='--final' in sys.argv[1:])
