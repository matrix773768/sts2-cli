"""Exact public-card transport, ownership of unique branches, and branch-only arithmetic."""


def collector(src, replace):
    src=('#[path="fast1_public_cards.rs"] mod fast1_public_cards;\nuse fast1_public_cards::CardTable;\n'
         'pub(super) fn compact_checks()->[u64;4]{fast1_public_cards::take_checks()}\n'+src)
    src=replace(src,'struct OpenMenu {','struct OpenMenu {\n    card_table:CardTable,')
    src=replace(src,'let (choices,reference)=if open{','let mut card_table=CardTable::default();let (mut choices,reference)=if open{')
    src=replace(src,'(out.choices,out.reference)','{card_table=out.card_table;(out.choices,out.reference)}')
    point='let s=PLAN_C.with(|v|v.borrow_mut().take().unwrap());end=Some(json!(spire_engine::public::boundary_board(&s)));'
    src=replace(src,point,point.replace('json!(spire_engine::public::boundary_board(&s))','out.card_table.encode(spire_engine::public::boundary_board(&s))'))
    src=replace(src,"{c_menu:&'a [Value],deck:D,score_only:bool,","{c_menu:&'a [Value],fast1_cards:&'a [Value],deck:D,score_only:bool,")
    src=replace(src,'let query=Query{c_menu:&choices,deck:', 'let query=Query{c_menu:&choices,fast1_cards:&card_table.rows,deck:')
    src=replace(src,'expected=choices[chosen]["end"].clone();','expected=choices[chosen]["end"].clone();card_table.expand(&mut expected);')
    src=replace(src,'else {log["options"]=Value::Array(choices);}',
                'else {for option in &mut choices {card_table.expand(&mut option["end"]);}log["options"]=Value::Array(choices);}')
    # Pop a unique frontier without cloning its Driver. When no sibling can
    # enter the queue, keep the newly returned Frame beside the current Driver.
    src=replace(src,'fn open_plan(root:', '''enum BranchFrame {
    Owned(spire_engine::entity_input::Frame),
    Shared(std::rc::Rc<(Driver,spire_engine::entity_input::Frame)>),
}
impl BranchFrame {
    fn frame(&self)->&spire_engine::entity_input::Frame {
        match self {Self::Owned(f)=>f,Self::Shared(p)=>&p.1}
    }
}
fn open_plan(root:''')
    src=replace(src,'let mut branch=node.parent.0.clone(); let mut before=&node.parent.1; let mut next_parent;',
                '''let (mut branch,mut frame)=match Rc::try_unwrap(node.parent) {
                Ok((driver,f))=>(driver,BranchFrame::Owned(f)),
                Err(shared)=>(shared.0.clone(),BranchFrame::Shared(shared)),
            };''')
    src=replace(src,'let Some(local)=(0..before.view().menu.len()).find','let before=frame.frame();let Some(local)=(0..before.view().menu.len()).find')
    old='''next_parent=Rc::new((branch.clone(),after)); before=&next_parent.1;
                    for &other in order.iter().skip(1){
                        if queue.len()>=limit {out.budget+=1;continue}
                        queue.push_back(Frontier{parent:next_parent.clone(),path:actions.clone(),next:other,reference:false,rank:node.rank});
                    }'''
    new='''let siblings=(order.len()-1).min(limit.saturating_sub(queue.len()));
                    out.budget+=order.len()-1-siblings;
                    frame=if siblings==0 {BranchFrame::Owned(after)} else {
                        let parent=Rc::new((branch.clone(),after));
                        for &other in order.iter().skip(1).take(siblings) {
                            queue.push_back(Frontier{parent:parent.clone(),path:actions.clone(),next:other,reference:false,rank:node.rank});
                        }
                        BranchFrame::Shared(parent)
                    };'''
    return replace(src,old,new)


def model(src,replace):
    # raw and avg feed the full actor/critic only. The compiled fast path has
    # battle=true, a tactical head and rho=0. The reference path stays complete.
    a=src.index('            let v = concat(&[&input.num[i], &self.mech[form]]);')
    b=src.index('            raw.push(v)',a)+len('            raw.push(v)')
    src=src[:a]+'            if !ranks_only {\n'+src[a:b]+';\n            }'+src[b:]
    src=replace(src,'let mut aux=vec![];let mut aux_mech=vec![];',
                'let mut aux=vec![];let mut aux_mech=vec![];let mut projected_roles=Vec::new();')
    src=replace(src,'let (o,mut q)=m.action(cache,&cats[n+i],s,d);',
                'let (o,mut q)=m.action(cache,&cats[n+i],s,d,!ranks_only,&mut projected_roles);')
    return src


def memory(src,replace):
    src=replace(src,'src:i32,tgt:i32)->(Row,Row)',
                'src:i32,tgt:i32,output_required:bool,roles:&mut Vec<(usize,bool,Row)>)->(Row,Row)')
    old='''for (i,layer) in [(src,&self.source),(tgt,&self.target)] {
            if let Ok(i)=usize::try_from(i){if c.valid[i]{add(&mut q,&layer.run(&c.entity[i]),1.);}}
        }'''
    new='''for (node,is_target,layer) in [(src,false,&self.source),(tgt,true,&self.target)] {
            if let Ok(i)=usize::try_from(node) {if c.valid[i] {
                if output_required {
                    add(&mut q,&layer.run(&c.entity[i]),1.);
                } else {
                    // This list lives for one evaluation and is indexed by the
                    // precise entity slot and projection role in that observation.
                    let at=roles.iter().position(|(j,t,_)|*j==i && *t==is_target)
                        .unwrap_or_else(||{roles.push((i,is_target,layer.run(&c.entity[i])));roles.len()-1});
                    add(&mut q,&roles[at].2,1.);
                }
            }}
        }'''
    src=replace(src,old,new)
    return replace(src,'let output=self.output.run(&q);',
                   'let output=if output_required {self.output.run(&q)} else {[0.;H]};')


def host_cards(query):
    """Expand only within this query. Slots, multiplicities and option order are unchanged."""
    table=query.pop('fast1_cards',None)
    if not table:
        return
    for option in query['c_menu']:
        end=option['end']
        if end.get('terminal') is True:
            continue
        for zone in ('hand','discard','exhaust','play','top','bottom'):
            end[zone]=[table[i] for i in end[zone]]
        end['bag']=[[table[i],count] for i,count in end['bag']]
