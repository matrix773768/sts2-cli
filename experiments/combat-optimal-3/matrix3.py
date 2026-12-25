from evidence3 import *
def matrix(i):
    m={(int(x['have']),int(x['take'])):x for x in rows('MARGINAL')if x['group']=='second'and int(x['i'])==i}
    p={(int(x['a']),int(x['b'])):x for x in rows('PAIR')if int(x['i'])==i}
    names='重锤 铁斩波 剑柄打击 耸肩无视 燃烧 Impervious'.split()
    out=['## '+IDS[i]]
    for field in ['gain','I','P']:
        out+=['','### '+dict(gain='条件边际',I='交互',P='P 与 W 实测条件边际')[field],'','|已有 ＼ 新增|'+'|'.join(names)+'|','|---|'+'---:|'*6]
        for a in range(1,7):
            cells=[]
            for b in range(1,7):
                row=p[min(a,b),max(a,b)]if field=='I'else m[a,b]
                mark=' †'if field=='I'and row['forced']=='1'else ''
                if field=='P':
                    assert row['P']==row['W']
                    if float(row['P_lo'])>0 or float(row['P_hi'])<0:mark=' *'
                cells.append(format(float(F(row[field])),'+.3f')+mark)
            out.append('|'+names[a-1]+'|'+'|'.join(cells)+'|')
    return '\n'.join(out)
if __name__=='__main__':
    header="""# 逐敌人对照

单位为 HP。行是第一张牌，列是待拿牌。条件边际为相对跳过少掉的 HP，交互为该边际减去从 D0 直接拿此牌的收益。

† 表示只由单卡和非负损失已知交互必负。实测表的星号表示逐格配对区间未含零。仅作探索，未做多重校正。五类单目标中两臂各场实损相同，因此并列一表。保留三位小数，精确分数和区间见 [PAIR](PAIR.csv) 与 [MARGINAL](MARGINAL.csv)。"""
    text=header+'\n\n'+'\n\n'.join(matrix(i)for i in range(5))+'\n'
    with (D/'MATRICES.md').open('x',encoding='utf8',newline='')as f:f.write(text)
