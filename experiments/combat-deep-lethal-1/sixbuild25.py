"""Add support for up to 720 physical histories by interning masks. Same legal moves and events."""
from ladderbuild import overlay_lesson,build,edit,DL,sys
def large(src,profile):
    overlay_lesson(src,profile)
    e=src/'src/environment.rs'
    e.write_text(edit(e.read_text('utf8'),'&&k<=4);','&&k<=6);'),'utf8')
    f=src/'src/bin/ladder.rs';x=f.read_text('utf8')
    for left,right in [
        ('round:u16,limit:','indexmask:BTreeMap<Vec<u32>,i64>,round:u16,limit:'),
        ('fn leaf(&mut self,m:u32,','''fn number(&mut self,ids:Vec<u32>)->i64{
        let next=self.indexmask.len()as i64;
        *self.indexmask.entry(ids).or_insert(next)
    }
    fn leaf(&mut self,ids:Vec<u32>,'''),
        ('        if code<0{','        let len=ids.len();let m=self.number(ids);if code<0{'),
        ('m.count_ones()as usize','len'),
        ('let m=ws.iter().fold(0,|acc,(i,_)|acc|*i);','let ids=ws.iter().map(|x|x.0).collect::<Vec<_>>();'),
        ('let at=self.data.len();','let m=self.number(ids);let at=self.data.len();'),
        ('new();let mut end=BTreeMap::<i32,u32>::new();','new();let mut end=BTreeMap::<i32,Vec<u32>>::new();'),
        ('*end.entry(n).or_insert(0)|=*id;','end.entry(n).or_default().push(*id);'),
        ('k<=4 &&','k<=6 &&'),('1u32<<code','code as u32'),
        ('let mut t=Study{round:','let mut t=Study{indexmask:BTreeMap::new(),round:'),
        ('json!({"cases":cases','json!({"sets":t.indexmask.into_iter().collect::<Vec<_>>(),"cases":cases')]:
        x=edit(x,left,right)
    assert x.count('self.leaf(m,')==3
    f.write_text(x.replace('self.leaf(m,','self.leaf(ids,'),'utf8')
if __name__=='__main__':build(DL,sys.argv[1],large)
