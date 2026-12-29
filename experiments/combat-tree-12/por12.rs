//! Public projection of the same POR subset planner used in the H2 studies.
//! Only a ranked public menu. The host driver and its RNG are inaccessible.
use super::Action;
use Action::*;
use std::cell::Cell;
use spire_engine::public::Board;
#[derive(Clone,Copy)]
struct View<'a>{combat:Option<&'a Board>,menu:&'a [Action],masked:Option<usize>}
struct Params{variant:usize}
fn cfg()->Params{Params{variant:5}}
mod anchor{pub fn price()->i32{0}}
#[path="combo.rs"] mod combo;
pub fn list(b:&Board,ops:&[super::kernel9::Binding],path:&[usize])->Vec<usize>{
    let ops:Vec<_>=ops.iter().map(|x|x.run).collect();
    combo::solve(View{combat:Some(b),menu:&ops,masked:None},6,path)
}
