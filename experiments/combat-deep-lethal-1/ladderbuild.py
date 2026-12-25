"""Private fixture adapter. No modifications to rules, clocks, or original assets."""
from build25 import *
ENV="""
impl Environment{
    pub fn lesson(&self,key:u64,k:usize,start:usize,world:usize,reverse:bool)->Self{
        let mut z=self.paired_world(key);
        let s=z.rm.combat.as_mut().unwrap();
        let p=&mut s.player;
        assert!(p.pinned_top.is_empty()&&p.pinned_bottom.is_empty()&&!p.deferred_draw_order);
        assert!(start+k<=p.draw.len()&&k<=4);
        if reverse {p.draw.reverse();}
        p.pinned_top.extend(p.draw[..start].iter().copied());
        p.pinned_bottom.extend(p.draw[start+k..].iter().copied());
        let mut a=p.draw[start..start+k].to_vec();
        let mut code=world;
        for i in 0..k{
            let j=code%(k-i);code/=k-i;
            p.draw[start+i]=a.remove(j);
        }
        assert_eq!(code,0);
        z
    }
}
"""
def overlay_lesson(src,profile):
    adapt(src,profile)
    e=src/'src/environment.rs'
    e.write_text(e.read_text('utf8')+ENV,'utf8')
    f=src/'src/bin/collect.rs';x=f.read_text('utf8')
    x=edit(x,'#[path="kernel.rs"] mod kernel;','#[path="kernel.rs"] mod kernel;\n#[path="ladder.rs"] mod ladder;')
    x=edit(x,'            if cut==Some(steps) {','''            let lesson=&job["por"]["lesson"];
            if top && (ncut || lesson["simulate"]==true) && lesson["at"].as_u64()==Some(steps as u64){
                assert!(queued.is_empty() && steps<=force_len && cut.is_none());
                let e=d.environment().lesson(lesson["deck"].as_u64().unwrap(),lesson["k"].as_u64().unwrap()as usize,
                     lesson["top"].as_u64().unwrap()as usize,lesson["world"].as_u64().unwrap()as usize,false);
                let mut fresh=Driver::from_environment(e);let visible=fresh.observe();
                assert!(visible.view().menu==frame.view().menu && visible.view().masked==frame.view().masked);
                d=fresh;frame=visible;
            }
            if cut==Some(steps) {''')
    x=edit(x,'            if nq.comparison!=0 { x["witness"]=json!(front::tags(nq.comparison)); }','''            if lesson["oracle"]==true{
                x["enumeration"]=ladder::tree(&d,lesson);
            }
            if lesson["check"].is_array(){x["replayed"]=ladder::physical(&d,lesson);}
            if nq.comparison!=0 { x["witness"]=json!(front::tags(nq.comparison)); }''')
    f.write_text(x,'utf8')
    f.with_name('ladder.rs').write_bytes((HERE/'ladder.rs').read_bytes())
if __name__=='__main__':build(DL,sys.argv[1],overlay_lesson)
