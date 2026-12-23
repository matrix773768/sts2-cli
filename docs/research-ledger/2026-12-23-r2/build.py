"""Python 3.9+ / offline / UTF-8. Run from any directory."""
import json, csv, re, html, hashlib
from pathlib import Path, PurePosixPath
p=Path(__file__).resolve().parent
o,s=[json.loads((p/k).read_text(encoding='utf8')) for k in ('overview.json','sources.json')]
with (p/'ledger.tsv').open(encoding='utf8',newline='') as f:
    lines=list(csv.reader(f, delimiter='\t'))[1:]
groups=o['groups']
status=o['statuses']
src=s['sources']
base='https://github.com/'+s['repo']+'/blob/'+s['ref']+'/'
assert re.fullmatch('[0-9a-f]{40}',s['ref'])
assert len(set(x[0] for x in lines))==len(lines)
revision=s['revision']
assert re.fullmatch('[a-z0-9-]+',revision)
assert re.fullmatch('[0-9a-f]{40}',s['through'])
assert re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}',s['date'])
links={}
for k,v in src.items():
    if v['path']:
        assert '..' not in v['path'] and not v['path'].startswith('/')
        assert re.fullmatch('[0-9a-f]{40}',v.get('ref',s['ref']))
        assert '\\' not in v['path'] and PurePosixPath(v['path']).as_posix()==v['path']
        links[k]='https://github.com/'+s['repo']+'/blob/'+v.get('ref',s['ref'])+'/'+v['path']
def show(k,mode):
    if k not in links: return '〔'+html.escape(src[k]['name'])+'〕'
    name=src[k]['name']
    local='../../../'+src[k]['path'] if k in links and 'ref' in src[k] else None
    if mode=='md':
        label='['+name+']('+links[k]+')'
        return label+(' [本地]('+local+')' if local else '')
    label='<a href="'+html.escape(links[k])+'" target="_blank" rel="noopener">'+html.escape(name)+'</a>'
    return label+(' <a href="'+html.escape(local)+'" target="_blank" rel="noopener">本地</a>' if local else '')
def save(name,t):
    (p/name).write_bytes((t.strip()+'\n').encode('utf8'))
for i,a,t,b,c,ks in lines:
    assert i[0] in groups and a in status and t and b and c and ks
    assert all(k in src for k in ks.split()),i
title='STS2 AI · 历史研究总账 · '+revision
subtitle=f"{s['date']}　/　{len(lines)} 个问题　/　{len(links)} 个仓库证据入口"
md=['# '+title,subtitle,o['intro'],o['scope'],'历史基点　['+s['repo']+' @ '+s['ref'][:8]+']('+base.replace('/blob/','/tree/')[:-1]+')　·　'+'　·　'.join(show(k,'md') for k in ('configs/rep-outer-official.json','CODEX_HANDOFF','combat-order-design','throughput-roadmap','bv-long-term'))]
md+=['本地增补截至 `'+s['through']+'`。新增证据可直接打开本地文件，来源名保留固定提交链接。[版本索引](../README.md)']
for h,ps in o['sections']: md+=['## '+h,'\n'.join('- '+t for t in ps)]
md+=['## 状态与研究索引','\n'.join('- **'+k+'**　'+v for k,v in status.items()),'| 线索 | 问题 | 状态 |\n|---|---|---|\n'+'\n'.join('| '+i+' | '+t+' | '+a+' |' for i,a,t,*_ in lines)]
E=html.escape
main=''
for g,gn in groups.items():
    md+=['## '+g+'　'+gn]
    main+=f'<section class="group" id="group{g}"><h2>{g}　{gn}</h2>'
    for i,a,t,b,c,ks in lines:
        if i[0]!=g:continue
        md += [f'### {i}　{t}　〔{a}〕',b,'**接续**　'+c,'**出处**　'+' · '.join(show(k,'md') for k in ks.split())]
        main+=f'<article id="{i}" data-group="{g}" data-state="{a}" data-sources="{E(ks)}"><header><a class="id" href="#{i}">{i}</a><h3>{E(t)}</h3><span class="tag s{list(status).index(a)}">{a}</span></header><p>{E(b)}</p><p class="next"><b>接续</b>　{E(c)}</p><footer>'+'　'.join(show(k,'html') for k in ks.split())+'</footer></article>'
    main+='</section>'
name='STS2-Research-Ledger-'+s['date']+'-'+revision
save(name+'.md','\n\n'.join(md))
overview=''.join('<details '+('open' if j==0 else '')+'><summary>'+E(h)+'</summary>'+''.join('<p>'+E(t)+'</p>' for t in ps)+'</details>' for j,(h,ps) in enumerate(o['sections']))
overview+='<details><summary>状态释义与证据版本</summary><p>'+E(o["scope"])+'</p>' + ''.join('<p><b>'+k+'</b>　'+E(v)+'</p>' for k,v in status.items())+'<p>'+show('configs/rep-outer-official.json','html')+' · 历史基点 '+E(s['ref'])+'<br>本地增补截至 '+E(s['through'])+'</p></details>'
buttons=''.join(f'<button data-code="{g}">{g}　{gn}</button>' for g,gn in groups.items())
opt=''.join('<option>'+k+'</option>' for k in status)
template=(p/'page.template').read_text(encoding='utf8')
for k,v in dict(title=title,subtitle=subtitle,overview=overview,main=main,opt=opt,buttons=buttons).items():
    template=template.replace('@@'+k+'@@',v)
assert '@@' not in template
save(name+'.html',template)
files=['README.md','overview.json','sources.json','ledger.tsv','build.py','page.template',name+'.md',name+'.html']
save('SHA256SUMS','\n'.join(hashlib.sha256((p/z).read_bytes()).hexdigest()+'  '+z for z in files))
print(subtitle)
