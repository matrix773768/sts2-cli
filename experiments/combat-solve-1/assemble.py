from ctxs import *
def source():
    s=(Z5/'build/bounds/code.rs').read_text().split('// Offline checker.')[0]
    assert s==chain4.chain_src().split('fn cost(g:G)')[0]
    # Packed keys have correlated low bits. Fold the high product into them.
    s=s.replace('fn finish(&self)->u64{self.0}', 'fn finish(&self)->u64{let a=self.0; a^(a>>32)}')
    return s+'\n'.join((Hs/f).read_text()for f in ['game.rs','value.rs','strict.rs','choose.rs','serve.rs'])
if __name__=='__main__':gens(sys.argv[1],source())
