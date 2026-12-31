"""Fresh diagnostic, same G9 root and simulation requests. Extra outcomes never reach POR."""
from variance_build import *
def derive10(tag):
    s=variant(tag).decode()
    s=once(s,'fn resample9(mut d:Driver','fn resample9(add:bool,mut d:Driver')
    s=once(s,'let outcome=resample9(d,f,','let outcome=resample9(i<24,d,f,')
    s=once(s,'            let mut vals=vec![];let mut gaps=0;','            let mut vals=vec![];let mut more=vec![];let mut gaps=0;')
    s=once(s,'                vals.push(scores);','''                vals.push(scores);
                if add{
                    let independent=ticket_fr(seed,485+offset as u64,level);
                    more.push(witness10(&branch,book,independent,steps));
                }''')
    s=once(s,'rows.push(json!([offset,vals,gaps]));','rows.push(json!([offset,vals,gaps,more]));')
    return s.encode()+b'\n'+(X/'witness.rs').read_bytes()
if __name__=='__main__':make(sys.argv[1],look=derive10)
