"""One independently confirmed alternative. Block at the current live prefix for the comparison."""
from direct_build import *
def strong(tag):
    code=direct(tag).decode()
    start=code.index('    if challenger!=best{',code.index('fn third('))
    end=code.index('    Some((chosen,json!',start)
    part='''    if challenger!=best{
        let request_info=json!({"comparison":true,"step":step,"salt":salt,"turn":b.turn,
            "options":plans.iter().map(|p|(&p.path,p.prior,p.source)).collect::<Vec<_>>(),
            "anchor":best,"challenge":challenger});
        let decision=request(request_info);
        status="limit";
        if decision.is_array(){
            let grid:Vec<Vec<i32>>=serde_json::from_value(decision).unwrap();
            assert_eq!(grid.len(),2);assert_eq!(grid[0].len(),num("confirm"));
            assert_eq!(grid[1].len(),num("confirm"));
            let (d,se)=delta(&grid[1],&grid[0],46.);
            let wins=|j:usize|grid[j].iter().filter(|&&x|x>0).count();
            let gain=d-par("floor")-par("risk")*se;
            status="verified";
            if gain>0.&&wins(1)>=wins(0){chosen=challenger;status="changed"}
            outcome=json!([d,se,gain]);confirm=json!(grid);
        }
    }
'''
    return (code[:start]+part+code[end:]).encode()
if __name__=='__main__':
    nb.overlay=host_overlay;nb.paint=strong;nb.combo=direct_combo;nb.make(sys.argv[1])
