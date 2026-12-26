from jobs4s import *
def driver():
    return {p.relative_to(H4s).as_posix():hashfile(p)for p in (H4s/'driver').rglob('*')if p.is_file()}
def freeze():
    rows=schedule()
    source=libs()
    tag='candidate'
    v=read(Z4s/'build'/tag/'meta.json')
    assert v['source']==source and v['driver']==hashfile(H4s/'driver/src/main.rs')
    assert all('full'in read(Z4s/f"dev/{r['rank']}.gz")for r in rows if r['part']=='build'and r['stage']!='base')
    assert git('rev-parse','HEAD')==BASE4s and not git('diff','--name-only') and not git('diff','--cached','--name-only')
    names=['pre.json','plan.json','scope-candidate.gz','selected.gz','controls.gz','export.json','pilot/controlled.gz','build/candidate/meta.json','build/candidate/service.exe']
    v=dict(at=now(),tier='L+',base=BASE4s,version='combat-math/1/v0.113.0',search=[4,3,1400,12000,34000,16,36],
        library=source,adapter=src4s(),driver=driver(),tag=tag,binary=v['binary'],n=len(rows),part=Counter(r['part']for r in rows),
        selected=sha(raw(rows)),inputs={k:hashfile(Z4s/k)for k in names})
    print(v['at'],v['binary'],v['n'],v['part'])
    put4s('lock.json',v);put4s(D4s/'LOCK.json',v)
def locked():
    rows=schedule();v=read(Z4s/'lock.json')
    assert v==read(D4s/'LOCK.json')and v['selected']==sha(raw(rows)) and libs()==v['library']and driver()==v['driver']
    assert all(hashfile(H4s/k)==h for k,h in v['adapter'].items())and all(hashfile(Z4s/k)==h for k,h in v['inputs'].items())
    assert len(set(r['donor']for r in rows))==len(rows)
    return rows
def run():
    rows=locked();data=actual(rows);lab=Host()
    try:
        for j,r in enumerate(rows):
            k=r['rank'];path=f'run/{k}.gz'
            if (Z4s/path).exists():continue
            pair={}
            for mode in (j%2,1-j%2):
                z=session(lab,r,data[r['entry']],mode,'candidate')
                pair['UD'[mode]]=z
                if 'error'in z:show(z);break
            put4s(path,pair)
            if 'error'in z:continue
            same(pair['U'],pair['D'])
            if r['stage']=='base':same(pair['D'],read(Z3s/f'run/{k}.gz')['D'])
            print(j+1,r['stage'],z['loss'],z['dead'],len(z['states']))
    finally:lab.close()
if __name__=='__main__':(freeze if sys.argv[1]=='freeze'else run)()
