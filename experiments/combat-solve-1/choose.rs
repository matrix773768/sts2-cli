// Approximate policy only. Each point is a realizable fragment.
// Score in tenths of HP with an interval of exchange rates. Alternatives
// competitive at either end remain live; prefer extra options after a draw.
impl Engine{
    fn select(&mut self,t:u8,g:G,_h:B,_b:B,m:&[Move],after:bool)->u32{
        let all=(1u32<<m.len())-1;
        if m.len()==1{return all}
        let dual=!g.h.contains(&0);
        let size=g.h[0]+g.h[1];
        if t<=2||size<=12{return all}
        let mut scores=[(0i32,0i32);32];
        let mut best=[i32::MAX;2];
        let mut idx=[0;2];
        let level=self.level;
        // Uncertain conversion of progress into future real HP. Do not
        // equate spending block with losing health. Retain both endpoints.
        let mid=if g.i==0{5+g.s as i32/2}else if dual{7+g.s as i32/2}else{3+g.s as i32/3};
        let margin=if level==0{2}else{4};
        let slopes=[(mid-margin).max(1),(mid+margin).min(16)];
        for (k,o)in m.iter().enumerate(){
            let y=o.g;
            let mut work=0i32;let mut near=0;
            for j in 0..2{
                if y.h[j]==0{continue}
                let life=(y.h[j]as i32+y.q[j]as i32-
                    (y.v[j]as i32*5).min(10)+y.w as i32*2).max(1);
                work+=life;
                let (d,n)=enemy_hit(y.i,y.m,y.s,j);
                near+=(d*n)as i32*(life-6).clamp(0,16)/4;
            }
            let c=o.c as i32*10+near;
            let q=[c+work*slopes[0],c+work*slopes[1]];
            for l in 0..2{if q[l]<best[l]{best[l]=q[l];idx[l]=k}}
            scores[k]=(q[0],q[1])
        }
        let mut keep=(1u32<<idx[0])|(1<<idx[1]);
        let slack=match level{0=>4,1=>9,2=>16,3=>25,_=>12};
        let width=if level>=2&&after{5}else if level>=1{3}else{2};
        // When confidence is poor, open additional choices near either
        // extreme. Bound the work; tie order of actual backup is unchanged.
        for _ in 0..width{
            if keep.count_ones()>=width{break}
            let mut low=slack+if after{slack}else{0};let mut pos=None;
            for (k,&(u,v))in scores[..m.len()].iter().enumerate(){
                if keep&(1<<k)!=0{continue}
                let dist=(u-best[0]).min(v-best[1]);
                if dist<=low{low=dist;pos=Some(k)}
            }
            if let Some(i)=pos{keep|=1<<i}else{break}
        }
        keep
    }
}
