"""Local Win32 measurements. Only the current generator and direct subprocess handles are bound."""
from pobase import *
from ctypes import wintypes as w
import struct,winreg
k=ctypes.WinDLL('kernel32',use_last_error=True)
ptr=ctypes.c_size_t
k.SetProcessAffinityMask.argtypes=[w.HANDLE,ptr]
k.GetProcessAffinityMask.argtypes=[w.HANDLE,ctypes.POINTER(ptr),ctypes.POINTER(ptr)]
def affinity(h=-1,m=None):
 h=int(h)
 if m is not None:assert k.SetProcessAffinityMask(h,m),ctypes.get_last_error()
 a=ptr();b=ptr()
 assert k.GetProcessAffinityMask(h,ctypes.byref(a),ctypes.byref(b)) and b.value==65535
 assert not m or a.value==m
 return a.value
def topology():
 b=ctypes.create_string_buffer(65536);n=w.DWORD();rows=[];i=0
 assert k.GetSystemCpuSetInformation(b,len(b),ctypes.byref(n),None,0)
 while i<n.value:
  size,t,cid,g,j,core,llc,node,eff,f=struct.unpack_from('<IIIH6B',b,i)
  assert t==g==0 and size>=32
  rows.append(dict(logical=j,core=core,group=g,efficiency=eff,flags=f));i+=size
 assert k.GetActiveProcessorGroupCount()==1 and affinity()==65535
 assert [(r['logical'],r['core'],r['efficiency'])for r in rows]==[(i,i if i>=8 else i&~1,int(i<8))for i in range(16)]
 with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'HARDWARE\DESCRIPTION\System\CentralProcessor\0')as key:
  name=winreg.QueryValueEx(key,'ProcessorNameString')[0]
 return dict(cpu=name,cores=rows,mask=affinity(),groups=1)
def meters():
 active=(ctypes.c_longlong*(16*6))()
 status=ctypes.windll.ntdll.NtQuerySystemInformation(8,active,ctypes.sizeof(active),None)
 power=(ctypes.c_uint32*(16*6))()
 code=ctypes.windll.powrprof.CallNtPowerInformation(11,None,0,power,ctypes.sizeof(power))
 return dict(busy=[(active[i+1]+active[i+2]-active[i])*1e-7 for i in range(0,96,6)]if status==0 else [],
  MHz=[power[i+2] for i in range(0,96,6)]if code==0 else [],t=clock())
def sizes(d):
 paths=[p for p in d.rglob('*') if p.is_file()]
 return dict(files=len(paths),bytes=sum(p.stat().st_size for p in paths),allocatedMax=sum(4096*((p.stat().st_size+4095)//4096+1) for p in paths))
