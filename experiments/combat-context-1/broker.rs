use serde_json::Value as V;
use std::io::BufRead;
fn main(){
    for line in std::io::stdin().lock().lines(){
        let q:V=serde_json::from_str(&line.unwrap()).unwrap();
        let mut out=vec![];
        for item in q.as_array().unwrap(){
            let s=item[0].as_array().unwrap();
            for x in item[1].as_array().unwrap(){
                for j in 0..x["menu"].as_array().unwrap().len(){
                    out.push(context::encode(x,s,j).into_iter().map(|u|u as f32).collect::<Vec<_>>());
                }
            }
        }
        println!("{}",serde_json::to_string(&out).unwrap());
    }
}
