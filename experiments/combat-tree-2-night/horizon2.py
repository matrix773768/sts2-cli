"""Before transfer. Separate previously unguided durable and multi-target terms."""
from highbank import *
def apply(v,local):
    from build1 import replace
    v=replace(v,'t.leaf<=4','t.leaf<=8')
    key='fn forecast(g:&Game,f:Front,style:usize)->i64{'
    v=replace(v,key,local('horizon')+'\n'+key+'\n    let variant=style;')
    v=replace(v,'let style=if related{style-2}else{style};','let style=if style>=5{1}else if related{style-2}else{style};')
    v=replace(v,'let extra=(left-priest)*priest.min(130)/160;',"""
        let extra=if matches!(variant,5|7|8){
            // Prefer removing a dangerous attacker early, allow racing a weak priest.
            let ramp=priest.min(115);
            let mut cost=0;
            for j in 0..2{
                if x[j]==0{continue}
                let atk=i64::from(x[111+j].min(9));
                let delta=if variant==8{126}else{145};
                cost+=i64::from(x[j])*ramp*(2+atk/6)/delta;
                danger+=(1850+1150*atk)*ramp/115;
            }
            cost
        }else{(left-priest)*priest.min(130)/160};""")
    return replace(v,'fee=fee.max(0);\n    if style>=2',"""if variant>=6{
        fee-=durable2(x,left,live,pace,variant);
    }
    fee=fee.max(0);
    if style>=2""")
def plans():
    return {a:land(i,c,6,3,g,m)for a,i,c,g,m in [
     ('Focus',5,36000,9,10),('Power',6,36000,9,10),('Joint',7,36000,9,10),('Force',8,36000,9,10),
     ('J100',7,100000,9,40),('J58',7,58000,9,40)]}
def run():
    suite(plans(),'v33','winter',select(),entry=gate26)
if __name__=='__main__':
    if sys.argv[1]=='run':run()
    else:compare('winter','WINTER')
