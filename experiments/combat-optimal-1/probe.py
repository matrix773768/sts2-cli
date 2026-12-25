from nativeio import *
def short(f):
    if 'board'not in f:return f
    b=f['board']
    def cards(l):return ''.join({'StrikeIronclad':'S','DefendIronclad':'D','AscendersBane':'C','Bash':'B','Slimed':'X'}[x['kind']] for x in l)
    return (b['hp'],cards(b['hand']),cards(b['exhaust']),b['powers'],[(e['hp'],e['attack'],e['powers'],e['block'])for e in b['enemies']],f.get('paid'))
if __name__=='__main__':
    lab=Lab()
    for i in range(8):
        z=lab(seed=i,init=True,actions=['E']*5)
        put(K/f'pilot/native/{i}.gz',z)
        print(i,*map(short,z[1:]),sep='\n')
    for seed in [5,6,7,3,0]:
        f=lab.start(seed)
        while 'board'in f:
            m=f['menu']
            a=next((a for t in 'BS' for a in m if a[0]==t),'E')
            f,=lab(actions=[a]);print(seed,a,short(f),f.get('menu') if seed==6 else '')
    lab.close()
