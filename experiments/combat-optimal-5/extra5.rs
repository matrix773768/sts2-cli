// Register 158 stores one card-local value. These domains admit at most
// one member of this list. Do not combine powers by reusing this field.
const AUX:usize=158;
const HATCHET:u8=118;
const BOLAS:u8=119;
const AXE:u8=120;
const REND:u8=121;
const SHACKLE:u8=122;
const PREP:u8=123;
const BOULDER:u8=124;
const BOMB:u8=125;
const PANIC:u8=126;
const SECRET_SKILL:u8=127;
const SECRET_ATTACK:u8=128;
const ANOINTED:u8=129;
const RESTLESS:u8=130;
fn study_extra(g:&Game)->Option<(usize,Card)>{
    (0..g.n).find(|&j|g.cards[j].kind>=HATCHET).map(|j|(j,g.cards[j]))
}
fn matches_secret(c:Card,ch:u8)->bool{
    if ch==18{skill(c)}else{c.hit!=0}
}
fn tutor(g:&Game,z:&mut State,k:usize,id:u8){
    let ch=if id==SECRET_ATTACK{19}else{18};
    let mut n=0;let mut pos=0;
    for j in 0..g.n{
        if matches_secret(g.cards[j],ch)&&count(z.b,j)>0{n+=count(z.b,j);pos=j}
    }
    if n==0{return}
    if n==1{take(&mut z.b,pos);add(&mut z.h,pos)}
    else{z.x[CHOICE]=ch;z.x[WAIT]=1+k as u8}
}
fn extra_end(g:&Game,s:&mut State){
    if s.x[AUX]==0{return}
    if let Some((_,c))=study_extra(g){
        if c.kind==BOMB{
            if s.x[AUX]&1!=0{for j in 0..4{s.hit(j,40+10*c.up)}}
            s.x[AUX]>>=1
        }
    }
}
fn extra_start(g:&Game,s:&mut State){
    if s.x[AUX]==0{return}
    if let Some((k,c))=study_extra(g){
        match c.kind{
            HATCHET|BOLAS=>{take(&mut s.r,k);add(&mut s.h,k);s.x[AUX]=0},
            PREP=>s.x[VIGOR]+=s.x[AUX],
            BOULDER=>{for j in 0..4{s.hit(j,s.x[AUX])}s.x[AUX]+=5},
            PANIC=>s.x[AUX]-=1,
            _=>()
        }
    }
}
