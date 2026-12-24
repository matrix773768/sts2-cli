"""Small replication table. Second statistical pathway uses producer per-fight records."""
from pobase import *
def eye(tags,duals):
 rows=[];consumed=0
 for t in tags:
  spec=read(Q/'plans'/f'{t}.json')
  for i in spec['ids']:
   for z in read(Q/'runs'/t/'rows'/f'{i}.gz'):
    arm=z['arm'];rows.append([i,z['seed'],arm,z['donor'],[
      [int(a['win']),a['hp'],a['potions'],a['cpu'],a['turns'] if duals else a['act1'],a['steps']if duals else a['boss2'],a['roots'],a['stepsOpen'],a['direct'],a['deep']]
     if a['ok']else None for a in z['items']]])
    consumed+=len(z['items'])
 return dict(fight=duals,count=consumed,rows=rows)
def main():
 parts=read(Q/'looks/panels.json')
 put(X/'paired.gz',dict(fights=eye(['AF'],True),natural=eye(parts,False),used=parts,
   tags={t:fh(Q/'plans'/f'{t}.json')for t in ['AF',*parts]},lock=fh(X/'protocol.json')),level=8)
if __name__=='__main__':main()
