from compile_tree import *
def proof_source():
    reader=Z3/'reader/reader.rs'
    assert pin(reader)==get(Z3/'closed.json')['private']['reader/reader.rs'][1]
    s=b.replace(reader.read_text(),'pub(super) fn execute(){',(HOME/'src/proof.rs').read_text()+'\npub(super) fn execute(){')
    # Include generating action index on every outcome.
    s=s.replace('f:Front,num0:u128','f:Front,idx:usize,num0:u128').replace('follow_law(g,p,v,n,d','follow_law(g,p,v,idx,n,d').replace('follow_law(g,&mut p,f,1,1','follow_law(g,&mut p,f,i,1,1').replace('println!("O {} {n}', 'println!("O {idx} {} {n}')
    return b.replace(s,'"check"=>replay_whole','"proof"=>prove(&g,initial,&net,&mut x),\n            "check"=>replay_whole')
def create():
    d=OUT/'proof';d.mkdir()
    save(d/'reader.rs',proof_source().encode())
    b.compile_one(d,'library',['--crate-type=rlib','--crate-name','combat_math_engine','--cfg','feature="meter"',b.eng/'lib.rs'])
    b.compile_one(d,'full',['--cfg','full','--extern','combat_math_engine=libcombat_math_engine.rlib','reader.rs','-o','full.exe'])
    print(pin(d/'full.exe'))
if __name__=='__main__':create()
