from build4s import *
if __name__=='__main__':
    execute(LIB,[str(TOOLS/'cargo.exe'),'fmt','--all'],'format')
    print(cargo(LIB,'test','test')[-1000:])
    print(cargo(LIB,'run --example resume','resume')[-500:])
