"""Offline common-continuation intervention. Frozen public actions only."""
import native_build as nb
from native_build import *
def host_overlay(s,tag):
    return once(overlay(s,tag),'&& steps<=force_len);','&& (steps<=force_len || force_len==0));')
def source(tag):
    original=paint(tag).decode()
    if tag.startswith('g'):
        original=once(original,'    if mode=="off"||*attempts', '''    if opt.get("second").is_some(){
        return choose_fr2(root,v,step,plans,best,original,_choices,salt,opt,attempts)
    }
    if mode=="off"||*attempts''')
        original+='\n'+(E/'choose.rs').read_text('utf8')
    return once(original,'    let b=v.combat?;\n    let num=|s:&str|opt[s].as_u64().unwrap()as usize;', '''    let b=v.combat?;
    if opt["mode"]=="reprice"{
        if step!=opt["at"].as_u64().unwrap()as usize{return None}
        assert_eq!(opt["anchor"],json!(plans[best].path));
        let path=opt["word"].clone();
        let j=plans.iter().position(|p|json!(p.path)==path).unwrap();
        return Some((j,json!({"status":"bound","committed":plans[j].path})))
    }
    let num=|s:&str|opt[s].as_u64().unwrap()as usize;''').encode()
def compile_one(tag):
    assert tag.startswith(('reval','g'))
    nb.overlay=host_overlay;nb.paint=source
    nb.make(tag)
if __name__=='__main__':compile_one(sys.argv[1])
