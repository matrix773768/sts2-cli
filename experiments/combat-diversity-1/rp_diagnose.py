"""Inspect only the pre-room/first-root distinction on rejected entries. No action or policy."""
from entrance import *
def main():
    safe(True)
    path=Z/'main';pilot=sys.argv[1:]!=['all']
    keys=['5d230f8abb4c2a96a54b'] if pilot else [t['unit'] for t in load(read(Z/'lock.json')['dispatch']) if (path/'worlds'/(t['unit']+'.json.gz')).exists() and (path/'worlds'/(t['unit']+'.json.gz')).stat().st_size<5000]
    if not pilot:keys.extend([row['id'] for p in read(path/'verified.json')['parts'] for row in load(p)['rows'] if not row['full']])
    cases=[];pre=Pipe('preflight')
    for k in sorted(set(keys)):
        x=obj(path/'worlds'/(k+'.json.gz'))
        if x['status']=='FULL':continue
        q,m,h=material(x['assignment']);root=pre.ask(q)
        case=dict(id=k,ref=pin(path/'worlds'/(k+'.json.gz')),meta=m,projection=root)
        if 'failure' not in root:
            p=root['entry'];b=root['opening']
            case.update(before=[p['hp'],p['max'],p['gold']],after=[b['hp'],b['max_hp'],b['gold']],
                enchant=[[v['kind'],v['enchantments']] for v in p['deck'] if v['enchantments']])
            print(k,case['before'],case['after'],case['enchant'],flush=True)
        cases.append(case)
    print(put(Z/('exam.json.gz' if pilot else 'issues.json.gz'),cases))
if __name__=='__main__':main()
