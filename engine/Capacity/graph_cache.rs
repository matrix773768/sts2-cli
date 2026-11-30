use crate::{
    cross_zone::graph::{Graph, Rules},
    entity_input::{Sample, Zone},
    entity_network::prepare::Packed,
};
pub struct GraphCache<'a> {
    rules: &'a Rules,
    previous: Vec<i32>,
    scratch: Vec<i32>,
    graph: Graph,
    pub hit: bool,
}
impl<'a> GraphCache<'a> {
    pub fn new(rules: &'a Rules) -> Self {
        Self {
            rules,
            previous: vec![],
            scratch: vec![],
            graph: Graph::default(),
            hit: false,
        }
    }
    pub fn get(&mut self, s: &Sample, p: &Packed) -> &Graph {
        let key = &mut self.scratch;
        key.clear();
        key.extend([s.entities.len() as i32, s.actions.len() as i32]);
        for (e, &f) in s.entities.iter().zip(&p.static_rows) {
            let count = if e.zone == Zone::Bag as i32 {
                s.values[e.value_offset as usize + 1]
            } else {
                0
            };
            key.extend([
                e.kind,
                e.zone,
                e.parent,
                e.position,
                e.identity,
                i32::from(f),
                count,
            ]);
        }
        for a in &s.actions {
            key.extend([a.kind, a.source, a.target])
        }
        self.hit = *key == self.previous;
        if !self.hit {
            self.graph = Graph::build(s, p, self.rules);
            std::mem::swap(&mut self.previous, key)
        }
        &self.graph
    }
}
