"""Read-only shortlist for DEEP-1 at 9a5f505a. Never starts a game or a worker."""
import argparse, csv, gzip, hashlib, json, sys
from pathlib import Path

PIN = '9c34575ca6c810dfd0d982610895d66e63079de0c128ff0c33737cb27f48a601'
def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def collect(path):
    buf = path.read_bytes()
    require(hashlib.sha256(buf).hexdigest()==PIN, 'Unexpected paired.gz. Check git revision 9a5f505a and Git LFS.')
    rows = json.loads(gzip.decompress(buf))['value']
    result=[]
    for r in rows:
        if (r.get('status')!='ok' or r.get('moves')!=192 or
            r.get('multi') is not False or r.get('barriers')!=0):
            continue
        i=r['i']
        result.append(dict(panel_i=i, ancestor=r['ancestor'], fight_j=r['j'], step_t=r['t'],
            archive='root' if i<384 else 'more', unit=i if i<384 else i-384,
            act=r['act'],room=r['room'],enemy=r['enc'],moves=r['moves'],barriers=r['barriers'],
            rawCount=r['rawCount'],pool_M=r['M']))
    require(len(rows)==670 and len(result)==57 and sum(r['step_t']==0 for r in result)==13,
            'Unexpected DEEP-1 panel')
    return sorted(result,key=lambda r:(r['step_t']!=0,r['panel_i']))

def enrich_one(r,tag,anc,rec,z):
    x=z['x']
    world=z['a']['world']
    t=x['step']
    b,legal=world['depth']['obs'][t][:2]
    ch=x['character']
    active=[e for e in b['enemies'] if e['hp']>0]
    require(tag==r['archive'] and anc==r['ancestor'] and rec['j']==r['fight_j'] and
            t==r['step_t'] and x['public']==rec['pub'], 'Root mismatch')
    require(len(active)==1 and ch['active']==1 and ch['moves']==192 and ch['barriers']==0 and
            len(b['hand'])==ch['hand'] and ch['energy']==b['energy'], 'Position mismatch')
    hand=[(v['kind'],v['cost'],v['level']) for v in b['hand']]
    simple=(len(hand)==5 and b['energy']==3 and b['choice'] is None)
    return dict(r, turn=ch['turn'],hero_hp=b['hp'],enemy_hp=active[0]['hp'],hand_n=len(hand),
                energy=b['energy'],pending=int(b['choice'] is not None),fit5_3=int(simple),
                hand=json.dumps(hand,ensure_ascii=False),root_menu=json.dumps(legal,ensure_ascii=False),
                public_digest=x['public'])

def enrich(repo,rows):
    sys.dont_write_bytecode=True
    sys.path.insert(0,str(repo/'experiments'/'combat-deep-1'))
    import deepstrata,deepreview
    enriched=[]
    for r in rows:
        tag,anc,rec=deepstrata.readroot(r['panel_i'])
        obj=deepreview.armfile(tag,rec['arms']['matrix'])
        enriched.append(enrich_one(r,tag,anc,rec,obj))
    return sorted(enriched,key=lambda r:(-r['fit5_3'],r['step_t']!=0,r['panel_i']))

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--repo',type=Path,default=Path.cwd())
    ap.add_argument('--paired',type=Path)
    ap.add_argument('--heavy',action='store_true',help='Read local DEEP-1 matrix artifacts via project readers')
    ap.add_argument('--out',type=Path,required=True,help='New CSV only')
    args=ap.parse_args()
    repo=args.repo.resolve()
    rows=collect(args.paired or repo/'docs/combat-deep-1/paired.gz')
    if args.heavy:
        rows=enrich(repo,rows)
    with args.out.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print('roots',len(rows),'step0',sum(r['step_t']==0 for r in rows))
    if args.heavy:
        print('5 cards, 3 energy, no pending choice',sum(r['fit5_3'] for r in rows))
if __name__=='__main__':
    main()
