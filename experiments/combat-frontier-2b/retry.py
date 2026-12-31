"""Retain every assigned ticket, including broken receipts, with full host stderr."""
from scope import *
import traceback
def worker(label,lane,total,only=False):
    start()
    text=inspect.getsource(eq.run)
    note='''                try:v=port.run(host,root,r,opt,False)['result']
                except Exception as e:
                    marker=f"fail/{label}/{g['name']}-{k}.gz"
                    evidence=[]
                    for fr in inspect.getinnerframes(e.__traceback__):
                        inst=fr.frame.f_locals.get('self')
                        if inst is not None and 'pipeline.py'in fr.filename:
                            z=Path(inst.work)/'stderr'
                            if z.exists():evidence.append(z.read_text(errors='replace'))
                    put(marker,dict(when=now(),msg=str(e),trace=traceback.format_exc(),evidence=evidence,request=opt,
                        idx=idx,j=j,col=k,ticket=env,order=order,runs=u))
                    print('RETAINED',marker,idx,flush=True)
                    raise'''
    assert text.count("                v=port.run(host,root,r,opt,False)['result']")==1
    text=text.replace("                v=port.run(host,root,r,opt,False)['result']",note)
    text=text.replace('if (OUT/key).exists():continue',"""if (OUT/key).exists():continue
            if (OUT/f"fail/{label}/{g['name']}-{k}.gz").exists():continue
            if only and (k,j)!=(1,16):continue""")
    env=dict(vars(eq),verify=lambda:None,setup=lambda:None,get=data,binary=binary,OUT=OUT,ticket=ticket,save_native=put,only=only,
       put=put,inspect=inspect,traceback=traceback)
    exec(text,env)
    env['run'](label,lane,total)
if __name__=='__main__':worker(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),len(sys.argv)>4)
