"""Specialize the *consumer* of U5313 to logits; keep the frozen arithmetic that feeds them."""
def specialize(src, replace):
    src = replace(src, 'outside,temp,audit).0', 'outside,temp,audit,false).0')
    src = src.replace('false,1.,false)', 'false,1.,false,false)')
    src = replace(src, 'scratch: &mut Messages, outside:bool, temp:f32, audit:bool,',
                  'scratch: &mut Messages, outside:bool, temp:f32, audit:bool, ranks_only:bool,')
    src = replace(src, '    pub fn run_phase(', '''    pub fn open_logits(&mut self,p:&Packed,g:&Graph)->Vec<f32>{
        // The R3 tactical head at rho=0 reads the independent rows and the local memory.
        // Other frozen configurations take the ordinary forward.
        if self.net.rho!=0. || self.net.memory.is_none() || !self.net.battle || self.net.tactical.is_none() {
            return self.run_phase(p,g,false,1.5,false).logits;
        }
        let check=*VERIFY.get_or_init(|| std::env::var_os("FAST1_VERIFY_LOGITS").is_some());
        let fast=|s:&mut Self|s.net.evaluate(p,g,Some(&mut s.slots),&mut s.messages,false,1.5,false,true).0.logits;
        if !check {return fast(self)}
        let flip=self.check_count%2==1;
        let mut reference=Vec::new();
        let mut measured=|state:&mut Self| {
            let t=Instant::now(); reference=state.net.evaluate(p,g,Some(&mut state.check_slots),&mut state.check_messages,false,1.5,false,false).0.logits;
            state.reference_ns+=t.elapsed().as_nanos() as u64;
        };
        if flip {measured(self);}
        let t=Instant::now();let result=fast(self);self.fast_ns+=t.elapsed().as_nanos() as u64;
        if !flip {measured(self);}
        assert!(result.iter().map(|v|v.to_bits()).eq(reference.iter().map(|v|v.to_bits())));
        self.check_count+=1;self.check_values+=result.len() as u64;
        result
    }
    pub fn fast1_checks(&self)->[u64;4]{[self.check_count,self.check_values,self.reference_ns,self.fast_ns]}
    pub fn run_phase(''')
    src = replace(src, "pub struct Session<'a> {", '''static VERIFY:std::sync::OnceLock<bool>=std::sync::OnceLock::new();
pub struct Session<'a> {
    check_slots:Vec<BaseSlot>,check_messages:Messages,check_count:u64,check_values:u64,reference_ns:u64,fast_ns:u64,''')
    src = replace(src, '            slots: vec![],', '''            slots: vec![],check_slots:vec![],check_messages:Messages::default(),
            check_count:0,check_values:0,reference_ns:0,fast_ns:0,''')
    src = replace(src, '        let mut msg = vec![[0.; H]; n];',
                  '        let (ac,vc)=if ranks_only {([0.;96],[0.;H])} else {\n        let mut msg = vec![[0.; H]; n];')
    src = replace(src, '        tick(&mut ns[3]);', '        (ac,vc)};\n        tick(&mut ns[3]);')
    src = replace(src, '        let max = logits.iter()', '''        if ranks_only {
            return (Prediction{logits,prob:vec![],values:[0.;2],aux:vec![]},x,ns);
        }
        let max = logits.iter()''')
    return src
