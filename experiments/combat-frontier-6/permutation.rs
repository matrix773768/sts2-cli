/// Called only on a fresh conditional copy. Never pin an unseen card as known.
/// Enumerate permutations of live, unpinned instances, retaining real public pins.
pub fn f6_permutation(&mut self,n:usize,mut ordinal:usize){
    let p=&mut self.rm.combat.as_mut().unwrap().player;
    let slots:Vec<_>=p.draw.iter().enumerate().filter_map(|(i,u)|
        (!p.pinned_top.contains(u)&& !p.pinned_bottom.contains(u)).then_some(i)).collect();
    assert_eq!(slots.len(),n);
    let mut keys:Vec<_>=slots.iter().map(|&i|p.draw[i]).collect();
    keys.sort_unstable();
    for i in slots{
        let j=ordinal%keys.len();ordinal/=keys.len();
        p.draw[i]=keys.remove(j);
    }
    assert_eq!(ordinal,0);
}
