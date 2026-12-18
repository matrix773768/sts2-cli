from outer import *
B=Z/'entry'
def build():
    safe()
    ref=read(legacy.OS1/'start.json')['engine']['wire']
    source=open_pin(ref).parents[2]
    assert ref['sha256']=='de63ddb824b1e423d5429f1b99eea26d461f45ea68489505efd23cadb585833a'
    tools=REPO.parent/'infra3a-tools'
    bins=next((tools/'build-rustup/toolchains').glob('*/bin'))
    target=B/'target'
    copy=B/('src'+str(time.time_ns()))
    shutil.copytree(source,copy)
    cargo=copy/'Cargo.toml'
    with cargo.open('a') as f:f.write('\n[[bin]]\nname="entry"\npath="src/bin/entry.rs"\n')
    src=(OLD/'observe.rs').read_text(encoding='utf8')
    assert src.count('out.push(row);')==1
    (copy/'src/bin/entry.rs').write_text(src.replace('out.push(row);','row["relics"]=json!(v.run.relics);out.push(row);'),encoding='utf8')
    env=dict(os.environ,PATH=str(bins)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(target),
             CARGO_HOME=str(tools/'build-cargo'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob('*gcc.exe'))))
    subprocess.run([bins/'cargo.exe','--config',tools/'local.toml','build','--offline','--locked',
                    '--release','-j','5','--features','rep3-probe','--bin','entry','--manifest-path',cargo],check=True,env=env)
    binary=target/'release/entry.exe'
    ref=put(B/'ready.json',dict(engine=ref,binary=pin(binary),overlay=sha(copy/'src/bin/entry.rs')))
    return binary
def main():
    safe()
    binary=open_pin(read(B/'ready.json')['binary']) if (B/'ready.json').exists() else build()
    with (OUT/'battles.csv').open(encoding='utf8') as f:
        targets={(r['id'],int(r['step'])):r for r in csv.DictReader(f)}
    need={i for i,t in targets};reg=obj(Z/'register.json.gz')
    batch=defaultdict(set)
    for s in reg['ordered']:
        if anon(s) in need:batch[reg['owner'][str(s)]].add(s)
    byid={};extra=[];data={}
    for i,ref in enumerate(reg['groups']):
        chunk=fast(ref);missing=set()
        for v in chunk['rows']:
            if v.get('inner'):missing.add(v['seed'])
            if v['seed'] in batch[i]:byid[anon(v['seed'])]=dict(seed=v['seed'],tape=v['tape'],detail=True)
        if missing:
            for q in chunk['refs']:
                meta=read(open_pin(q))['extra']
                if not missing.intersection(meta['seeds']):continue
                for r in fast(meta['bundle']):
                    if r['seed'] in missing:
                        for name,step,info in r['issues']:
                            extra.append(dict(id=anon(r['seed']),name=name,t=step,reason=info.get('failure','other')))
    assert len(byid)==168
    with subprocess.Popen([str(binary)],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as w:
        for uid,v in byid.items():
            w.stdin.write(packed(v)+b'\n');w.stdin.flush()
            z=orjson.loads(w.stdout.readline());assert z['steps']==len(v['tape'])
            for row in z['rows']:
                k=uid,row['i']
                if k in targets:
                    target=targets[k];data[target['battle']]=row
        w.stdin.close();assert w.wait(timeout=15)==0
    assert len(data)==246
    proof=[dict(battle=r['battle'],id=r['id'],rod='TungstenRod' in str(data[r['battle']]['relics']),loss_blocked=int(r['no_loss'])) for r in targets.values()]
    print(Counter((k['rod'],k['loss_blocked']) for k in proof),Counter((x['name'],x['reason']) for x in extra))
    table('entries.csv',proof);table('legacy_issues.csv',extra)
    print(put(B/'sample.json.gz',dict(examples=data,build=pin(B/'ready.json'))))
if __name__=='__main__':main()
