"""Re-issue only stdin write failures on an already exited build. Never replace the native failure."""
from pobase import *
def authorize():
 p=Q/'runs/scale'
 t=read(Q/'plans/scale.json')
 culprit=p/'rows/Clue/1239264365.json'
 c=read(culprit)
 assert not c['ok']and c['id']==346 and 'RuntimeError:'in c['reason']
 dump=next((p/'faults').glob('c-36308-1239264365-*.json'))
 z=read(dump);assert z['seed']==c['seed'] and z['room']=='MYTES_NORMAL'and z['wanted']!=z['reached']
 assert [n for n in z['wanted']if z['wanted'][n]!=z['reached'][n]]==['exhaust']
 assert sorted(map(sig,z['wanted']['exhaust']))==sorted(map(sig,z['reached']['exhaust']))
 wire=R/'engine/InfraFast1/pipeline.py';text=wire.read_text('utf8').splitlines()
 assert text[70].strip()=='proc.stdin.flush()' and text[69].strip().startswith('proc.stdin.write(')
 tickets={}
 for i,k in ((348,'Clue'),(349,'L'),(350,'Clue')):
  seed=t['seeds'][i];ticket=p/'rows'/k/f'{seed}.json'
  r=read(ticket);assert not r['ok']and r['arm']==k and r['seed']==seed and r['id']==i
  assert 'pipeline.py", line 71, in run' in r['reason'] and r['reason'].strip().endswith('OSError: [Errno 22] Invalid argument')
  assert r['when']==c['when']and r['stderr']==c['stderr']and r['code']==c['code']
  assert not(p/'raw'/k/f'{seed}.gz').exists()
  tickets[ticket.relative_to(p).as_posix()]=fh(ticket)
 put(p/'unissued.json',dict(tickets=tickets,original=bind(culprit,p),fault=bind(dump,p),protocol=fh(wire),at=now(),
  why='Immediately following native exit, stdin.flush failed at initial send on same dead stream, identical stderr. No response. Same ticket only.'))
 print(now(),len(tickets))
if __name__=='__main__':
 with writer():verify();authorize()
