from cohort2 import *
def run(group,variants,width):
    for c in variants.split(','):
        bits={'even':6415,'even_shift':6927}[c]
        single(group,'e2',c,0,bits,4,'H',H_BUDGET=width)
if __name__=='__main__':
    if sys.argv[1]=='one':run(*sys.argv[2:])
    else:partition(['even','even_shift'],lambda x:['one','pilot',x,sys.argv[1]])
