from base4 import *
TAG='38ae61e15dbf48'
CAT={r['id']:r for r in read(G/f'engine/{TAG}.json.gz')}
def build():
 src=(PARENT/'trace.rs').read_text('utf8')
 assert fh(PARENT/'trace.rs')==read(PARENT/'MANIFEST.json')['local']['trace.rs'][1]
 src=src.replace('PowerKind::DarkEmbrace','PowerKind::Juggernaut').replace('for (k,&amt) in [PowerKind::Strength','for (ii,(k,&amt)) in [PowerKind::Strength').replace('.zip(&x[7..13]){','.zip(&x[7..13]).enumerate(){').replace('if k==PowerKind::FeelNoPain && x[12]!=0','if ii==5')
 # Explicitly bind the fixture to one attackable enemy. Retain native power IDs, true sequence and hp/shield split per hit.
 src=src.replace('assert_eq!(nxt,p.exhaust.len());','''assert_eq!(nxt,p.exhaust.len());
 row.extend_from_slice(&[-401,0,0,0]);
 for (pos,r) in l.rows().iter().enumerate(){
  if let EventLogEntry::DamageReceived{receiver:LogCreature::Monster{..},unblocked,blocked,..}=&r.entry{
   row.extend_from_slice(&[pos as i32,2,*unblocked,*blocked]);
  }
 }''')
 put('micro4.rs',src)
 engines=[]
 for index,rec in enumerate(read(PARENT/'engine.json')):
  a=rec['args'][:];a[2]=str(X/'micro4.rs');a[-1]=str(OUT/f'trace{index}.exe')
  assert a[-2]=='-o'and not Path(a[-1]).exists()
  r=subprocess.run(a,env=dict(os.environ,PATH=str(Path(a[0]).parent)+os.pathsep+os.environ['PATH']),creationflags=0x08000000,capture_output=True)
  if r.returncode:raise RuntimeError(r.stderr.decode('utf8','replace')[:1100])
  engines.append(dict(args=a,hash=fh(a[-1])))
 put(OUT/'engine.json',engines);put('engines.json',[dict(index=i,hash=r['hash'],source=fh('micro4.rs'))for i,r in enumerate(engines)])
 print(now(),[r['hash']for r in engines])
def code(c,up=0):return 2*CAT[c]['idx']+up
def command(uid,c,up,hand,energy,block,hp,shield,mods):
 # S D F A J enemy-F, plus a passive unrelated player Rupture.
 s,d,f,a,j,enemy=mods
 role=int(any(CAT[k]['role']=='Silent'for k in (c,*hand)))
 return [uid,role+2*int(bool(a)),73,block,energy,hp,shield,s,d,f,j,1,enemy,8,code(c,up),*[code(k)for k in hand]]
def native(calls,index=1):
 path=OUT/f'trace{index}.exe'
 assert fh(path)==read('engines.json')[index]['hash']
 proc=subprocess.run([path,'single'],input=b''.join(enc(c)[1:-1].replace(b',',b' ')+b'\n'for c in calls),capture_output=True,creationflags=0x08000000)
 if proc.returncode:raise ValueError(proc.stderr.decode('utf8','replace')[:400])
 y=list(map(orjson.loads,proc.stdout.splitlines()));assert len(y)==len(calls)
 return y
def stream(v):
 assert len(v)==2 and v[0][18]&1
 row=v[1];cut=row.index(-401,23)
 return [row[i:i+4] for i in range(23,cut,4)]
if __name__=='__main__':
 with job('build'):build()
