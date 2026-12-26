if let Some(s)=q["seed"].as_u64(){
            if q["prefix"].is_array(){
                assert!(std::env::var_os("OPTIMAL_4").is_none());
                let mut d=Driver::new(s as u32);
                let mut f=d.observe();
                for a in q["prefix"].as_array().unwrap(){
                    let raw=a.as_u64().unwrap() as usize;
                    let k=(0..f.view().menu.len()).find(|i|f.native_index(*i)==Some(raw)).unwrap();
                    f=d.step(&f,k).unwrap();
                }
                state=Some((d,f))
            }else if q["control"].is_object(){
                let mut d=Driver::from_environment(Environment::controlled(s as u32,&q["control"]));
                let f=d.observe();state=Some((d,f))
            }else{state=Some(begin(s as u32))}
        }
        if let Some(mode)=q["change"].as_str(){
            let mut env=state.as_ref().unwrap().0.environment().clone();
            spire_engine::rep3_witness::hidden(&mut env,mode=="order",mode=="rng");
            let mut d=Driver::from_environment(env);
            let f=d.observe();state=Some((d,f))
        }
