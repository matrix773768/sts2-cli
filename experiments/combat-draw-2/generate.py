from compile2 import *
def patch(v):
    w=v['wide12.rs']
    w=once(w,'pub struct Row{','pub struct Row{pub real:f64,')
    w=once(w,'for k in 0..4{','for k in 0..crate::math12::solver::draw_width(){')
    w=once(w,'0.6151][k]','0.6151][k%4]')
    w=once(w,'out.push(Row{id:','out.push(Row{real:h-l,id:')
    v['wide12.rs']=w
    x=v['math12.rs']
    x=once(x,'struct Trace2 {','struct Trace2 { physical:f64,')
    x=once(x,'let t=Trace2{via:row.via','let t=Trace2{physical:row.real,via:row.via')
    x=once(x,'pool12:Option<Store>,grid12:','flags_d:u64,count_d:[u64;12],pool12:Option<Store>,grid12:')
    x=once(x,'pool12:None,grid12:', '''flags_d:opt_d("D2",0),count_d:[0;12],pool12:None,grid12:''')
    x=once(x,'let mut q=Search2::blank(&g','let mut q=Search2::blank(&g')
    x=once(x,'q.link=self.push(src,k,d+1,p*a.p,','q.link=self.push(src,k,d+1,p*self.reach_d(&a),')
    x=once(x,'let limit=match self.cfg.groups','if self.flags_d&16!=0{return rep}\n        let limit=match self.cfg.groups')
    x=once(x,'''sum+=q.law.p*(q.law.t.via+self.value(q));
                    lo+=q.law.p*(q.law.t.via+l);
                    hi+=q.law.p*(q.law.t.via+h);''','''let atom=self.real_d(&q.law);
                let p=q.law.p;
                if self.flags_d&1!=0&&p!=atom {
                    sum+=p*(q.law.t.via+q.init)+atom*(self.value(q)-q.init);
                }else{sum+=p*(q.law.t.via+self.value(q));}
                if self.flags_d&4!=0&&p>atom {
                    if atom>0.{lo+=atom*(q.law.t.via+l);}
                    hi=f64::INFINITY;
                }else{
                    lo+=p*(q.law.t.via+l);
                    hi+=p*(q.law.t.via+h);
                }''')
    x=once(x,'fn solve12(&mut self,index:u64){', (HOME/'audit.rs').read_text().join(['}\npub(crate) fn draw_width()->usize{opt_d("D2_K",4).clamp(1,32) as usize}\n','\nimpl Search2<\'_>{\n'])+'''fn solve12(&mut self,index:u64){
    let timer=Instant::now();
    self.branch2();
    let pre=self.nodes[0].win;
    let elapsed=timer.elapsed().as_nanos();
    self.finish_d(index);
    self.log_d(index,pre,self.nodes[0].win,elapsed,timer.elapsed().as_nanos()-elapsed);
 }
 fn finish_d(&mut self,index:u64){''')
    x=once(x,'fn finish_d(&mut self,index:u64){\n    self.branch2();','fn finish_d(&mut self,index:u64){')
    v['math12.rs']=x
    v['tree9.rs']=once(v['tree9.rs'],'rows.iter().filter(|v:&&V|!v["s"].is_null()).count()as u64','q["step_d"].as_u64().unwrap_or(0)+rows.iter().filter(|v:&&V|!v["s"].is_null()).count()as u64')
    return v
if __name__=='__main__':build(sys.argv[1],patch(inputs()))
