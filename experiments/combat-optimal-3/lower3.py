from make3 import *
def code3():
    s=source3('r17').split('fn main()')[0]
    s=s.replace('struct Reader{','struct Reader{mult:U,corr:HashMap<(G,B),U>,').replace('Self{a,nd,','Self{mult:ZERO,corr:HashMap::new(),a,nd,')
    s=s.replace('if t==0{return ZERO}', 'if t==0{return ZERO}if t==10{if let Some(&x)=self.corr.get(&(g,b)){return x}}')
    s=s.replace('self.cache.insert((g,b,t),val);','if t==10{val=product_u(val,self.mult)}self.cache.insert((g,b,t),val);')
    assert 'self.corr.get' in s and 'val=product_u' in s
    return s+(X/'lower.rs').read_text('utf8')
def limbs(x):
    assert 0<=x<2**1088
    return [(x>>(64*k))%(1<<64)for k in range(17)]
def evaluate(pot,exe,verbose=True):
    m=1
    for g,b,v in pot:m=math.lcm(m,F(v).denominator)
    def line(row):return ' '.join(map(str,row))+'\n'
    data=line(limbs(m))+''.join(line(g+b+limbs(int(F(v)*m)))for g,b,v in pot)
    started=time.perf_counter()
    z=subprocess.run([exe],input=data.encode(),stdout=-1,stderr=None if verbose else -1,check=True)
    cnt=list(map(int,z.stdout.split()));assert cnt[0]==len(pot)
    return dict(common=str(m),counts=cnt,wall=time.perf_counter()-started)
if __name__=='__main__':
    tag='lb1';f=K/'build'/f'{tag}.rs'
    put(f,code3().encode())
    compile_fast(tag,str(f.with_suffix('')))
    f=K/'results/potential.gz'
    out=evaluate(read(f)['values'],K/'build'/tag/'dp.exe')
    out['sha']=hashfile(f);put(K/'results/lower.json',out);print(out)
