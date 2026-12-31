from forge import *
import native_ext as extension
def look(tag):
    return extension.source('reval')+b'\n'+b"""
pub(super) fn risky_draw(root:&Driver,v:View,path:&[usize])->Option<usize>{
    if path.len()<2{return None}
    let(mut d,mut f)=visible(root,v,0x4f01_abc2_7230_80f2)?;
    let mut risk=false;
    for (j,&a)in path.iter().enumerate(){
        let before=d.observe();let b=before.view().combat?;
        let (t,z,n)=(b.top.len(),b.bottom.len(),b.bag.len());
        f=advance(&mut d,&f,a)?;
        if d.environment().outcome().is_some(){return None}
        let full=d.observe();let after=full.view().combat?;
        if risk&&(after.top.len()<t||after.bottom.len()<z){return Some(j+1)}
        if t+z>0&&after.bag.len()>n&&after.top==b.top&&after.bottom==b.bottom{risk=true}
    }
    None
}
"""
def changed(s,tag):
    t=extension.host_overlay(s,tag)
    t=once(t,'            let (change,receipt)=look10::compare','            let (change,mut receipt)=look10::compare')
    t=once(t,'            log["look10"]=receipt;\n            if let Some(path)=change {','''            let selected=change.as_ref().unwrap_or(&proposal);
            let cut=look10::risky_draw(d,v,selected);
            if let Some(w)=cut.filter(|&w|w<selected.len()){
                assert!(w>0);
                let prev=&selected[..w];
                receipt["resource"]=json!({"status":"revealed","committed":prev,"full":selected});
                queued=prev.iter().copied().collect();
                expected=Value::Null;
                log["look10"]=receipt;
            }else if let Some(path)=change {
                log["look10"]=receipt;''')
    t=once(t,'                    queued.clear();expected=Value::Null;native=path[0];\n                }\n            }','''                    queued.clear();expected=Value::Null;native=path[0];
                }
            }else{log["look10"]=receipt;}''')
    return t
if __name__=='__main__': make('gcut',look=look,host=changed,combo=nb.combo)
