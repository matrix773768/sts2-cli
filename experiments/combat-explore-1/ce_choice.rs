            // Only for the training intervention. Never called on a sampled branch.
            if job["ce1"]==true && practice && sampled.is_none() && b.turn<=7 {
                let mut paths=Vec::new();
                let mut full=Vec::new();
                for opt in &choices {
                    paths.push(route_bindings(&d,&opt["actions"]));
                    full.push(opt["actions"].clone());
                }
                let mut prefixes=Vec::new();
                if let Some(pr)=log["prefixes"].as_array(){
                    for row in pr{
                        if let Some(path)=row["prefix"].as_array(){
                            let mut x=path.clone();x.push(row["reveal_action"].clone());
                            let a=Value::Array(x);paths.push(route_bindings(&d,&a));prefixes.push(a);
                        }
                    }
                }
                let original=if queued.is_empty(){vec![native]}else{queued.iter().copied().collect()};
                let play:Vec<_>=v.menu.iter().enumerate().filter_map(|(i,act)|{
                    if v.masked==Some(i){return None}
                    if let PlayCard{hand_idx,..}=act{
                        let c=&b.hand[*hand_idx as usize];Some(json!([i,c.kind,c.level,c.card_type]))
                    }else{None}
                }).collect();
                let msg=json!({"ce1":steps,"turn":b.turn,"original":original,"paths":paths,"full":full,
                   "prefix":prefixes,"rank":ranked,"play":play,"exits":choices.iter().map(|opt|opt["end"]["terminal"]==true && opt["end"]["hp"].as_i64().unwrap_or(0)<=0).collect::<Vec<_>>()});
                println!("{}",msg);std::io::stdout().flush().unwrap();
                let mut line=String::new();std::io::stdin().read_line(&mut line).unwrap();
                let ans:i64=serde_json::from_str(&line).unwrap();
                if ans>=0{
                    let i=ans as usize;let n=choices.len();
                    let seq=if i<n {&choices[i]["actions"]}else{&prefixes[i-n]};
                    let raw:Vec<usize>=seq.as_array().unwrap().iter().map(|z|z.as_u64().unwrap() as usize).collect();
                    assert!(!raw.is_empty() && raw!=original && !paths[i].is_null());
                    assert!(raw[0]<v.menu.len() && v.masked!=Some(raw[0]));
                    queued=raw.into_iter().collect();
                    expected=if i<n {choices[i]["end"].clone()}else{Value::Null};
                    if i<n {card_table.expand(&mut expected);}
                    log["ce1"]=json!(i);
                }
            }
