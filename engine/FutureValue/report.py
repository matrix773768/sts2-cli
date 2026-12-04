"""Validate archived REP-12F asset bindings before packaging the results."""

from fv_contract import ASSET, OUT, RAW, bindings, read, sha, write


def anchors(value):
    if isinstance(value, dict):
        if {'path','sha256','bytes'} <= value.keys():
            yield value
        for child in value.values():
            yield from anchors(child)
    elif isinstance(value, list):
        for child in value:
            yield from anchors(child)


def verify(entry, visited, nested=False):
    part = entry['path']
    key = (part,entry['sha256'])
    if key in visited:
        return
    where = ASSET / part
    assert where.stat().st_size == entry['bytes'] and sha(where) == entry['sha256'], part
    visited.add(key)
    if nested and ('-index.json' in part or '/indices/' in part):
        for child in anchors(read(where)):
            verify(child, visited)


def historical_pointer(name):
    return name.startswith('pre-live-pin-') or name in ('build-pre-live-pin','tape-gate-pre-live-pin')


def main():
    checked = set()
    receipts = []
    ledgers = []
    superseded = []
    for file in sorted(OUT.glob('*.json')):
        if file.name == 'archive.json' or file.name == 'smoke.json' and not read(file)['all_native']:
            continue
        data = read(file)
        if 'phase' in data:
            log = RAW / data['log']
            assert data['drained'] and log.is_file()
            receipts.append(dict(phase=data['phase'],args=data['args'],exit=data['exit'],forced=data['forced'],
                cpu=data['cpu'],wall=data['end']-data['begin'],begin=data['begin'],end=data['end'],
                receipt=file.name,log=bindings(log)))
        if historical_pointer(file.stem):
            superseded.append(file.name)
        else:
            for pin in anchors(data):
                verify(pin, checked, nested=True)
        ledgers.append(dict(file=file.name,sha256=sha(file),bytes=file.stat().st_size))
    write(OUT/'archive.json',dict(verified_assets=len(checked),ledgers=ledgers,superseded=superseded,receipts=receipts))
    print('Verified',len(checked),'external assets and',len(ledgers),'repository ledgers',flush=True)


if __name__=='__main__':
    main()
