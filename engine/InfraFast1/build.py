"""Build two isolated collectors from the exact archived engines. All source edits use checked anchors."""
import os
import shutil
import subprocess
import sys

from fast1_paths import ARMS, ASSET, BUILD, HERE, OUT, REPO, save, sha
from actor import specialize


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'Expected one source anchor: {old}')
    return text.replace(old, new)


def collector(s, future, ranks_only=True):
    s = replace(s, 'parent:std::rc::Rc<Driver>, path:',
                'parent:std::rc::Rc<(Driver,spire_engine::entity_input::Frame)>, path:')
    s = replace(s, 'let parent=Rc::new(shell);', 'let parent=Rc::new((shell,frame));')
    s = replace(s, 'let mut branch=(*node.parent).clone();',
                'let mut branch=node.parent.0.clone(); let mut before=&node.parent.1; let mut next_parent;')
    # The sibling snapshot owns the frame that step() produced for that same Driver.
    start = s.index('fn open_plan(')
    before, part = s[:start], s[start:]
    part = replace(part, 'let before=branch.observe();', '')
    part = replace(part, 'let parent=Rc::new(branch.clone());',
                   'next_parent=Rc::new((branch.clone(),after)); before=&next_parent.1;')
    part = replace(part, 'parent:parent.clone(),path:actions.clone()', 'parent:next_parent.clone(),path:actions.clone()')
    s = before + part
    if ranks_only:
        s = replace(s, 'let g=net.graph(&local,&p,r);let pred=net.1.borrow_mut().run_phase(&p,&g,false,1.5,false);\n    all_ranked(v,&ranked_actions(&p,&pred.logits))',
                    'let g=net.graph(&local,&p,r);let logits=net.1.borrow_mut().open_logits(&p,&g);\n    all_ranked(v,&ranked_actions(&p,&logits))')

    s = replace(s, 'let raw=encoder.encode(v,a);\n    let mut filtered=raw.clone();',
                'let mut filtered=battle_local::local(encoder.encode(v,a),v,true);\n    let alternative=filtered.actions.iter().any(|c|{let y=v.menu[c.native_menu_index as usize];!blood(v,y)&&!matches!(y,DiscardPotion{..})});')
    s = replace(s, 'let local=battle_local::local(&filtered,v,true);', 'let local=filtered;')
    s = replace(s, '&& raw.actions.iter().any(|c|{let y=v.menu[c.native_menu_index as usize];!blood(v,y)&&!matches!(y,DiscardPotion{..})})',
                '&& alternative')
    # The transport already sent the complete options. The Python endpoint restores the same list
    # in the native episode before verification. Unscored and singleton menus stay inline.
    s = replace(s, 'log["options"]=json!(choices);',
                'if choices.len()>=2 {log["fast1_echoed_options"]=Value::Bool(true);} else {log["options"]=Value::Array(choices);}')
    fields = '"c_menu":choices,' + ('"future_packets":packets,' if future else '') + '"deck":v.run.deck,"score_only":!reference'
    # Direct Serialize of references avoids constructing a second serde_json::Value tree.
    rust = ('#[derive(serde::Serialize)] struct Query<\'a,D:serde::Serialize> {c_menu:&\'a [Value],deck:D,score_only:bool,'
            + ('future_packets:&\'a [Value]' if future else '') + '} '
            + 'let query=Query{c_menu:&choices,deck:&v.run.deck,score_only:!reference,'
            + ('future_packets:&packets' if future else '') + '}; '
            + 'println!("{}",serde_json::to_string(&query).unwrap());')
    # In REP-12F packets are a JSON value vector.
    s = replace(s, 'println!("{}",json!({'+fields+'}));', rust)
    s = replace(s, '"search_log":menu_log,"settled":settled,', '"search_log":null,"settled":null,')
    s = replace(s, '"fork":fork.as_ref().map(|x|(&x.1,&x.2,&x.3))}));',
                '"fork":fork.as_ref().map(|x|(&x.1,&x.2,&x.3))}));\n        let episode=report.last_mut().unwrap(); episode["search_log"]=Value::Array(menu_log); episode["settled"]=Value::Array(settled);')
    # Weights live for a lane; each request gets fresh Driver, policy session and episode locals.
    s = replace(s, 'net: &Policy, work: &Path, jobs: &Value)',
                'net: &Policy, work: &Path, jobs: &Value, outside_net: Option<&Net>)')
    a = s.index('let outside_net=if jobs.as_array()')
    b = s.index('let mut file', a)
    return s[:a] + 'let outside_policy=outside_net.map(Policy::new);\n    ' + s[b:]


def without_logit_probe(src):
    start=src.index('            if std::env::var_os("FAST1_VERIFY_LOGITS")')
    end=src.index('            if args[1]=="collect"',start)
    src=src[:start]+src[end:]
    src=replace(src,'            let policy=Policy::new(&net);\n','')
    return replace(src,'collect::run(&a,&f,&r,&policy,work,&jobs',
                   'collect::run(&a,&f,&r,&Policy::new(&net),work,&jobs')


def build(pre_actor=False, compact=False):
    toolroot = REPO.parent / 'infra3a-tools'
    bins = next((toolroot / 'build-rustup/toolchains').glob('*/bin'))
    result = {}
    for arm in ('A32', 'O64'):
        tag, exe, pin = ARMS[arm]
        assert sha(ASSET / pin['path']) == pin['sha256']
        original = ASSET / 'engine-builds' / tag / 'engine'
        work = (BUILD/'pre-actor-source' if pre_actor else BUILD/'compact-source' if compact else BUILD) / tag
        shutil.copytree(original, work, dirs_exist_ok=True)
        paths = ['src/bin/collect.rs', 'src/bin/rep4a1.rs']
        if not pre_actor:
            paths.append('src/capacity/model.rs')
            actor = work / paths[2]
            actor.write_text(specialize(actor.read_text(encoding='utf8'),replace),encoding='utf8')
        path = work / paths[0]
        path.write_text(collector(path.read_text(encoding='utf8'), arm=='O64',not pre_actor), encoding='utf8')
        if compact:
            import row_fast
            path.write_text(row_fast.collector(path.read_text(encoding='utf8'),replace),encoding='utf8')
            actor.write_text(row_fast.model(actor.read_text(encoding='utf8'),replace),encoding='utf8')
            paths.append('src/capacity/action_memory.rs')
            memory=work/paths[-1]
            memory.write_text(row_fast.memory(memory.read_text(encoding='utf8'),replace),encoding='utf8')
            # Emit the measured source bytes even after a Git CRLF checkout.
            public_cards=(HERE/'public_cards.rs').read_text(encoding='utf8').rstrip('\n')+'\n\n'
            (work/'src/bin/fast1_public_cards.rs').write_bytes(public_cards.encode('utf8'))
        path = work / paths[1]
        src = path.read_text(encoding='utf8')
        # Research collector only; allocation counters are used by other CLI benchmark modes.
        src = replace(src, '#[global_allocator]\nstatic METER: Meter = Meter;',
                      '#[global_allocator]\nstatic ALLOCATOR: System = System;')
        src = replace(src, 'let exp = Path::new(&args[2]);',
                      'assert!(matches!(args[1].as_str(),"stream"|"collect")); let exp = Path::new(&args[2]);')
        a = src.index('    if args[1] == "worker" {')
        b = src.index('        return;', src.index('    if args[1] == "collect" {', a))
        src = src[:a] + '''    if args[1] == "collect" || args[1] == "stream" {
        let net = Net::load(work, &f, &r);
        let mut outside_net = None;
        loop {
            let jobs = if args[1]=="stream" {
                let mut line=String::new();
                if std::io::stdin().read_line(&mut line).unwrap()==0 {break}
                serde_json::from_str(&line).unwrap()
            } else {read_json(&work.join("jobs.json"))};
            let outside=jobs.as_array().unwrap().iter().any(|j|j["task"]=="A" && j["local"]==true);
            if outside && outside_net.is_none() {
                outside_net=Some(Net::load(Path::new(&std::env::var("REP6B_OUTSIDE").unwrap()), &f, &r));
            }
            let policy=Policy::new(&net);
            collect::run(&a,&f,&r,&policy,work,&jobs,if outside {outside_net.as_ref()} else {None});
            if std::env::var_os("FAST1_VERIFY_LOGITS").is_some() {
                std::fs::write(work.join("actor-checks.json"),serde_json::to_vec(&policy.1.borrow().fast1_checks()).unwrap()).unwrap();
            }
            if args[1]=="collect" {break}
            println!("FAST1_EPISODE_READY");
        }
''' + src[b:]
        if pre_actor:
            src=without_logit_probe(src)
        if compact:
            marker='                std::fs::write(work.join("actor-checks.json")'
            src=replace(src,marker,'                std::fs::write(work.join("compact-checks.json"),serde_json::to_vec(&collect::compact_checks()).unwrap()).unwrap();\n'+marker)
        path.write_text(src, encoding='utf8')
        target = work.parent / ('target' if arm=='A32' else 'target-future')
        env = dict(os.environ, PATH=str(bins)+os.pathsep+os.environ['PATH'], CARGO_TARGET_DIR=str(target),
                   CARGO_HOME=str(toolroot/'build-cargo'),
                   CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob('*gcc.exe'))))
        cmd = [bins/'cargo.exe', '--config', toolroot/'local.toml', 'build', '--offline', '--release',
               '-j', '4', '--features', 'rep3-probe', '--bin', exe, '--manifest-path', work/'Cargo.toml']
        subprocess.run(cmd, env=env, check=True)
        binary = BUILD / ('pre-actor-bin' if pre_actor else 'compact-bin' if compact else 'bin') / (exe+'.exe')
        binary.parent.mkdir(exist_ok=True)
        shutil.copyfile(target/'release'/(exe+'.exe'), binary)
        result[arm] = dict(source={f:sha(original/f) for f in paths}, modified={f:sha(work/f) for f in paths},
                           original=pin, binary=binary.relative_to(ASSET).as_posix(), sha256=sha(binary))
        if compact:
            result[arm]['modified']['src/bin/fast1_public_cards.rs']=sha(work/'src/bin/fast1_public_cards.rs')
    save(OUT/('build-pre-actor.json' if pre_actor else 'build-compact.json' if compact else 'build.json'), result)


if __name__ == '__main__':
    assert not ('--pre-actor' in sys.argv and '--compact' in sys.argv)
    build('--pre-actor' in sys.argv,'--compact' in sys.argv)
