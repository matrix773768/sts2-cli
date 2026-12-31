from pilot3 import *
F=variants['k'];U=dict(F,common=True,erase=True)
more={'g':U,'l':dict(U,cols=16),'a':dict(U,bridge=False,layers=4),'i':dict(F,common=True),'z':dict(F,erase=True)}
variants.update(more)
if __name__=='__main__':run(sys.argv[1],int(sys.argv[2]))
