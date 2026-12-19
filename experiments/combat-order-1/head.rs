// Reader for the existing U5313 last affine layer. The reference forward remains intact.
thread_local! {
    static CO_ROWS: std::cell::RefCell<Vec<([f32;64],f32,f32)>>=Default::default();
    static CO_ENABLE:std::cell::Cell<bool>=const {std::cell::Cell::new(false)};
    static CO_HEAD:std::cell::RefCell<Option<Vec<f32>>>=Default::default();
    static CO_BASE:std::cell::RefCell<Vec<f32>>=Default::default();
}
pub fn co_begin(on:bool,source:&Value) {
    CO_ENABLE.with(|c|c.set(on));
    CO_HEAD.with(|r|*r.borrow_mut()=if on {source.as_array().map(|a|{
        assert_eq!(a.len(),65);a.iter().map(|z|z.as_f64().unwrap() as f32).collect()
    })}else{None});
}
pub fn co_stop(){CO_ENABLE.with(|c|c.set(false));}
pub fn co_active()->bool{CO_ENABLE.with(|c|c.get())}
pub fn co_weights()->Vec<f32>{CO_BASE.with(|v|v.borrow().clone())}
pub fn co_rows()->Vec<([f32;64],f32,f32)>{CO_ROWS.with(|c|std::mem::take(&mut *c.borrow_mut()))}
fn co_hidden(layer:&Linear<64,1>,a:Row,other:f32,adjust:f32) {
    CO_BASE.with(|c|{
        let mut w=c.borrow_mut();
        if w.is_empty(){w.push(layer.bias[0]);w.extend(layer.weight.iter().map(|r|r[0]));}
    });
    CO_ROWS.with(|c|c.borrow_mut().push((a,other,adjust)));
}
pub fn co_logits()->Option<Vec<f32>>{
    CO_HEAD.with(|h|h.borrow().as_ref().map(|w|CO_ROWS.with(|v|{
        v.borrow().iter().map(|(x,rest,a)|{
            let mut y=w[0];for i in 0..64{y+=x[i]*w[i+1];}y+rest+a
        }).collect()
    })))
}
