"""Focused regression checks for the tape verifier hook and public card dictionary."""
import copy
import gzip
import json

from fast1_paths import OUT,PANEL,RAW,save
from row_fast import host_cards


def run():
    from pipeline import p
    packet=json.loads(gzip.decompress((RAW/'experience'/'formal-A32-1-original-0-32'/
                      'pass-1'/f'{PANEL[0]}.json.gz').read_bytes()))
    def response(proof):
        def simulator(jobs,exe):
            assert exe==p.AUDIT
            assert jobs==[dict(seed=packet['world']['world'],native_tape=packet['world']['tape'])]
            return [proof]
        return simulator
    world=[packet['world']]
    assert p.tape_audit.verify(world,p.AUDIT,simulator=response(packet['proof']))==[packet['proof']]
    violations=[]
    for name,mutate in [('hash',lambda x:x.update(hash='corrupted')),
                        ('settlement',lambda x:x['settlements'][0].__setitem__(1,-1000))]:
        invalid=copy.deepcopy(packet['proof'])
        mutate(invalid)
        try:
            p.tape_audit.verify(world,p.AUDIT,simulator=response(invalid))
        except AssertionError:
            violations.append(name)
        else:
            raise AssertionError(f'Corrupted {name} passed tape verification')

    # Same card kind, distinct public cost, two repeated slots and a terminal candidate.
    table=[dict(kind='StrikeIronclad',cost=c) for c in [0,1]]
    state=dict(hand=[1,0,1],top=[0],bottom=[],play=[],exhaust=[],discard=[1],bag=[[0,2],[1,1]],terminal=None)
    terminal=dict(hp=0,terminal=True)
    q=dict(fast1_cards=table,c_menu=[dict(end=state),dict(end=terminal)])
    host_cards(q)
    assert 'fast1_cards' not in q and state['hand']==[table[1],table[0],table[1]]
    assert state['top']==[table[0]] and state['discard']==[table[1]]
    assert state['bag']==[[table[0],2],[table[1],1]] and terminal==dict(hp=0,terminal=True)
    checks=dict(actual_tape=PANEL[0],accepted_original=True,rejected_corrupted=violations,
                public_facts='distinct costs, order, duplicate slots, multiset, terminal')
    demo=RAW/'experience/produce-O96-1-1'/'pass-0'/f'{PANEL[0]}.json.gz'
    if demo.exists():
        original=RAW/'experience/formal-O96-1-original-0-32'/'pass-1'/demo.name
        assert gzip.decompress(demo.read_bytes())==gzip.decompress(original.read_bytes())
        checks['production_entry']={'arm':'O96','world':PANEL[0],'exact_experience':True}
    save(OUT/'regressions.json',checks)


if __name__=='__main__':
    run()
