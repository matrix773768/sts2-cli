        if let Some(n)=q["micro"].as_u64(){
            let input:Vec<usize>=q["actions"].as_array().unwrap().iter().map(|a|a.as_u64().unwrap()as usize).collect();
            let start=std::time::Instant::now();
            for _ in 0..n{
                let mut work=std::hint::black_box(&*d).clone();
                let mut next=work.step(f,input[0]).unwrap();
                for k in input.iter().skip(1){next=work.step(&next,*k).unwrap()}
                std::hint::black_box(next);
            }
            println!("{}",start.elapsed().as_nanos());std::io::stdout().flush().unwrap();continue
        }
