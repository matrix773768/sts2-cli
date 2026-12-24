"use strict";
const $=id=>document.getElementById(id), source=JSON.parse($("data").textContent).runs;
const colors=['#106e68','#cb7530','#597fc0','#99689f','#6a7b3b','#ab5251','#487da1','#88734d'];
const ns={A:'缩小甲虫',B:'知识恶魔',C:'猎人杀手',D:'乐加维林族母'};
const titles={AP:'零费牌让第四次出牌成为可能',ARef:'加宽多收 106 个候选，首选未变',BP:'先结束回合，随后还有一次选择',BW48:'八条路线都接受了瓦解',CP:'先打第三张攻击，踩踏就降到零费',CW48:'十二次尝试都停在随机屏障',DP:'没有完整候选时，如何选第一步'};
const highlights={
 AP:[[5,'首条路线'],[103,'最高 #34'],[192,'截断处']],ARef:[[103,'最高 #34'],[193,'补上结束'],[363,'队列清空']],
 BP:[[7,'#0 瓦解'],[19,'#2 瓦解'],[76,'#16 最高'],[139,'#35 提交']],BW48:[[7,'首条路线'],[47,'#7 提交']],
 CP:[[13,'关键分叉'],[15,'直走碰壁'],[132,'首次胜路'],[134,'另一胜路']],CW48:[[13,'关键分叉'],[48,'最后一次屏障']],
 DP:[[1,'喝药停下'],[5,'抽牌屏障'],[192,'四项报价']]};
const note={
 AP:'4 张一费牌加 1 张零费「愤怒」。先看搜索器如何一次走到结束，再观察它回到别的首动。192 步里有 116 次出牌和 76 次结束回合。',
 ARef:'预算上限 384。第 193 步给原先截断的路线补上结束回合。第 363 步队列耗尽，保留 #34。这是同根加宽参考。',
 BP:'结束回合后还要选瓦解或心灵腐化。两项优先级相同，先取码 0。排队的另一项在第 76 和 139 步才进入候选表。',
 BW48:'真实 W-48 单独执行。第 47 步得到 #7，末选为瓦解，第 48 步又开始一条路线。与 P 的前 48 步比较时请看下方队列差异。',
 CP:'第 13 步后，优先打踩踏只把敌人打到 14 HP。恢复同一前缀，先打双重打击或无休手斧，再出免费踩踏，两条路线都以 64 HP 结算。',
 CW48:'两条胜路的关键兄弟在第 13 步已进入队列，本次没有走到。四个首动分别取两份条件样本，喝格挡药水与熔融之拳同价，保留喝药。',
 DP:'主搜索在喝发光水或结束回合时停在未知抽牌之前。另用八份条件样本比较四个首动，最终由喝药转为铁斩波。'};
const stopName={C:'C 边界',terminal:'胜利结算',unknown_draw:'未知抽牌',mechanism_rng:'机制随机',budget:'预算截断',budget_pending:'选择中截断'};
const arm=k=>k.endsWith('W48')?'W-48':k.endsWith('Ref')?'W-safe@384':'P · W-safe@192';
const esc=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const tag=(s,c='')=>`<span class="badge ${c}">${s}</span>`, num=(x,n=4)=>x==null?'—':Number(x).toFixed(n);
const table=(h,rows,cls='')=>`<div class="scroll ${cls}"><table><thead><tr>${h.map(x=>`<th>${x}</th>`).join('')}</tr></thead><tbody>${rows.join('')}</tbody></table></div>`;
const row=(items,cl='',i=null)=>`<tr class="${cl} ${i!=null?'jump':''}" ${i!=null?`data-go="${i}"`:''}>${items.map(x=>`<td>${x}</td>`).join('')}</tr>`;
const go=(i,s,cl='')=>`<button class="smallbtn ${cl}" data-go="${i}">${s}</button>`;
const opts=(d,t)=>d.events.filter(e=>e.type===t), one=(d,t)=>d.events.find(e=>e.type===t);
function index(d){
 let q=[],held=[],f=null,u=[{at:0,path:[],post:d.root,children:{}}],tries=[],ids=[],current,dead=0,active=false;
 for(const e of d.events){
  let i=e.at,z=u[i];
  if(e.type==='init'){
   e.order.forEach(code=>q.push([0,code]));
  }else if(e.type==='pop'){
   q.shift();f=[e.parent,e.code];current={...e,start:i+1};tries.push(current);active=true;
  }else if(e.type==='step'){
   z=u[i]={...e,children:{},attempt:current};u[e.parent].children[e.code]=i;f=null;
  }else if(e.type==='order'){
   e.order.slice(1+e.take).forEach(c=>held.push([i,c]));f=[i,e.order[0]];
  }else if(e.type==='push'){
   if(e.front)q.unshift([i,e.code]);else q.push([i,e.code]);
  }else if(e.type==='after')z.post=e.state;
  else if(e.type==='combo')z.combo=e;
  else if(e.type==='stop'){
   z.stop=e;if(e.state!=null)z.post=e.state;
   current.end=i;current.stop=e;dead++;active=false;
  }else if(e.type==='admit'){
   z.id=e.id;z.ambiguous=e.ambiguous;ids.push(i);current.id=e.id;
  }
  if(e.type!=='pop'){
   z.queue=q.slice();z.held=held.slice();z.direct=f;z.formed=ids.length;z.done=dead;z.active=active;
  }
 }
 const order=one(d,'init').order,score=one(d,'score'),commit=one(d,'commit');
 return {...d,u,order,tries,ids,score,commit,local:one(d,'local'),prices:one(d,'prices'),
   final:commit.id==null?u.find(z=>z.depth===1&&z.code===commit.path[0]).at:ids[commit.id]};
}
const docs=Object.fromEntries(Object.entries(source).map(([k,v])=>[k,index(v)]));
let key='AP',d=docs.AP,i=0,filter=-1,mode='queue',all=false;
const state=n=>d.states[n],after=t=>state(d.u[t].post),cn=s=>d.names[s]||s,
 root=()=>state(d.root), color=j=>colors[d.order.indexOf(j)], card=c=>cn(c.id)+'+'.repeat(c.level),
 action=(s,j)=>d.actions[s.menu[j]], powers=p=>p.map(([x,v])=>cn(x)+' '+v).join(' · ')||'无能力',
 path=t=>t?[...path(d.u[t].parent),t]:[];
function describe(s,j,full=false){
 const [type,h,target]=action(s,j), tgt=target===0?' → '+cn(s.enemy.id):'';
 if(type==='card'){
  const c=d.cards[s.hand[h]];
  return card(c)+(full?` · 槽 ${h} / I${s.instances[h]} · ${c.cost} 费${tgt||(c.target==='AllEnemies'?' → 全体':c.target==='Self_'?' → 自己':'')}`:'');
 }
 if(type==='end')return '结束回合';
 if(type==='choice')return '选'+cn(s.choice.options[h][0])+(full?` · Some(${h})`:'');
 return (type==='drink'?'喝':'弃')+cn(s.potions[h])+(full?' · 槽 '+h+tgt:'');
}
const label=(t,full=false)=>t?describe(state(d.u[t].pre),d.u[t].code,full):'根';
const branch=j=>`${j} · ${describe(root(),j)}`;
const seen=()=>d.u.filter(z=>z.at>0&&(filter<0||filter===z.first));
const keep=(p,j)=>filter<0||filter===(p?d.u[p].first:j);
function choose(k){
 key=k;d=docs[k];filter=-1;mode='queue';i=0;
 let a=k[0],o=d.origin;
 $('tabs').innerHTML=Object.entries(ns).map(([x,s])=>`<button data-key="${x}P" class="${a===x?'on':''}">${x}　${s}</button>`).join('');
 $('heading').innerHTML=`<div><div class="row"><h1>${ns[a]}</h1>${tag(a==='A'?'第一幕 · 弱怪':a==='B'?'第二幕 · Boss':a==='C'?'第二幕 · 强怪':'第一幕 · Boss')}${tag('单目标','win')}</div><div class="hint">${a==='A'?'DEEP-1':'POR-3'} · ${o.panel} ${o.i} / ${o.j}　原场次 ${o.fight}　决策 ${o.step}　｜　${titles[key]}</div></div><div class="row">${Object.keys(docs).filter(x=>x[0]===a).sort((a,b)=>a.length-b.length).map(x=>`<button data-key="${x}" class="${x===key?'on':''}">${arm(x)}</button>`).join('')}</div>`;
 $('filter').innerHTML='<option value="-1">全部首动</option>'+d.order.map(j=>`<option value="${j}">${branch(j)}</option>`).join('');
 $('pos').max=$('slider').max=d.stats.steps;$('total').textContent='/ '+d.stats.steps;
 $('marks').innerHTML=`<div class="row markers">${[...new Set([0,48,96,144,192,240,288,336,d.stats.steps])].filter(t=>t<=d.stats.steps).map(t=>go(t,t||'根')).join('')}</div><div class="row markers">${highlights[key].map(([t,s])=>go(t,s)).join('')}${go(d.final,'提交路线','primary')}</div>`;
 $('track').innerHTML=d.u.slice(1).map(z=>`<i data-go="${z.at}" style="background:${color(z.first)}" title="${z.at} · ${label(z.at)} · ${branch(z.first)}"></i>`).join('');
 compare();render();
}
function seek(t,precise=true){
 t=Math.max(0,Math.min(d.stats.steps,Math.round(+t||0)));
 if(filter>=0&&t&&d.u[t].first!==filter){
  if(precise)filter=-1;
  else t=seen().reduce((best,z)=>Math.abs(z.at-t)<Math.abs(best-t)?z.at:best,0);
 }
 i=t;render();
}
function shift(a){let xs=[0,...seen().map(x=>x.at)];seek(xs[xs.indexOf(i)+a]??i)}
function change(j){filter=j;seek(j<0?i:seen()[0].at)}
function render(){
 const z=d.u[i],s=i?state(z.pre):root(),p=after(i),n=d.stats.steps;
 $('pos').value=$('slider').value=i;$('filter').value=filter;$('prev').disabled=!i;$('next').disabled=!seen().some(x=>x.at>i);
 for(let el of $('track').children){const t=+el.dataset.go;el.className=t===i?'cursor':filter>=0&&filter!==d.u[t].first?'dim':''}
 $('meters').innerHTML=`<span>尝试 <b>${z.n||0}</b> / ${d.tries.length}</span><span>已入表 <b>${z.formed}</b></span><span>排队 <b>${z.queue.length}</b></span><span>限额未入队 <b>${z.held.length}</b></span>`;
 const active=i?action(s,z.code):[],ended=z.stop,status=ended?stopName[ended.why]:i?'扩展中':'搜索起点';
 const delta=(a,b)=>b==null||b===a?'':` <span class="delta">→ ${b}</span>`;
 const menu=s.hand.map((v,x)=>{
  let c=d.cards[v],used=active[0]==='card'&&active[1]===x,code=s.menu.findIndex((a,j)=>action(s,j)[0]==='card'&&action(s,j)[1]===x&&s.mask!==j);
  return `<div class="card ${c.kind==='Skill'?'skill':''} ${used?'picked':''}"><div class="spread"><span class="cost" title="当前费用">${c.cost}</span><span class="slot">${x} / I${s.instances[x]}</span></div><b>${card(c)}</b><code>${c.id}</code><small>${code<0?'不可打出':'菜单 '+code}${c.base!==c.cost?' · 原 '+c.base+' 费':''}</small></div>`;
 }).join('');
 let stateInfo=i?`<strong>t${i}　${label(i,true)}</strong>　${tag('码 '+z.code)} <span class="hint">尝试 ${z.n}　深度 ${z.depth}　来自 ${z.parent?'t'+z.parent:'根'}</span>`:'<strong>从这手牌出发</strong>　<span class="hint">每次转移只试一条边，可以回到先前的分叉。</span>';
 let next=i?(p?`动作后　${p.hand.map(v=>card(d.cards[v])).join('、')||'手牌空'}　·　${powers(p.powers)}　·　${p.potions.map(cn).join('、')||'无药水'}${p.choice?'　·　待选 '+p.choice.options.map(o=>cn(o[0])).join(' / '):''}`:ended.why==='terminal'?'原生胜利结算，终局 HP '+ended.hp+'。终点只返回 HP，没有补造手牌。':'屏障处停止。没有读取秘密结果，条件样本在主搜索以外结算。'):'左上角为当前费用，右上角为手牌槽 / 本地实例。高亮表示本步所用的牌。';
 $('board').innerHTML=`<div class="spread"><h2>${i?'动作前的公开盘面':'初始公开盘面'}</h2>${tag(status+(z.id!=null?' · #'+z.id:''),ended&&ended.why!=='C'?'warn':'win')}</div>
 <div class="status"><div><div class="spread"><b>铁甲战士</b><span class="metric">${s.hp}${delta(s.hp,p?.hp??ended?.hp)} <small style="display:inline">/ ${s.max} HP</small></span></div>能量 ${s.energy}${delta(s.energy,p?.energy)}　格挡 ${s.block}${delta(s.block,p?.block)}<small>${powers(s.powers)}</small></div>
 <div><div class="spread"><b>${cn(s.enemy.id)}</b><span class="metric">${s.enemy.hp}${delta(s.enemy.hp,p?.enemy.hp)} <small style="display:inline">/ ${s.enemy.max} HP</small></span></div>格挡 ${s.enemy.block}${delta(s.enemy.block,p?.enemy.block)}　意图 ${s.enemy.attack?.join(' × ')||({DebuffStrong:'强减益',Debuff:'减益'}[s.enemy.intent]||s.enemy.intent)}<small>${powers(s.enemy.powers)}</small></div></div>
 <div class="spread"><h3>手牌 · ${s.hand.length}</h3><span class="hint">${s.potions.map(cn).join('、')||'无药水'}　${s.choice?'待选 '+s.choice.options.map((o,j)=>j+' '+cn(o[0])).join(' / '):''}</span></div>
 <div class="cards">${menu}</div>${!menu?'<small>当前没有手牌。</small>':''}<div class="call">${stateInfo}</div><p>${next}</p>
 <details class="thin"><summary>公开细节与实例变化</summary>${[s,...i&&p?[p]:[]].map((v,j)=>`<p><b>${j?'之后':'当前'}</b>　${v.phase} · ${v.enemy.id} · ${powers(v.enemy.powers)}</p><small>${v.hand.map((c,k)=>'I'+v.instances?.[k]+' '+card(d.cards[c])+'('+d.cards[c].cost+')').join('　')}</small><small>遗物　${v.relics.map(([x,h])=>cn(x)+(h==null?'':' '+h)).join(' / ')}</small><small>弃牌　${v.discarded.map(c=>card(d.cards[c])).join(' / ')||'空'}　消耗　${v.exhausted.map(c=>card(d.cards[c])).join(' / ')||'空'}</small>`).join('')}</details>`;
 const spent=j=>d.u.filter(x=>x.first===j),high=Math.max(...d.order.map(j=>spent(j).length));
 $('budget').innerHTML=`<div class="spread"><h2>按首动拆解预算</h2>${tag(n+' 次转移')}</div><p class="hint">浅色为全程，深色为已走。点选一行筛选首动。</p>
 <div class="legend">${d.order.map(j=>{let v=spent(j),col=color(j),a=v.filter(x=>x.at<=i).length;return `<button class="branch ${filter===j?'on':''}" data-filter="${j}" title="已走 ${a} / ${v.length}"><i style="background:${col}"></i><span>${branch(j)}</span><span class="bar"><i style="background:${col};width:${100*v.length/high}%"></i><i style="background:${col};width:${100*a/high}%"></i></span><span class="num">${v.length}</span></button>`}).join('')}</div>
 <hr class="rule"><h3 class="green">本例看点</h3><p class="thin">${note[key]}</p><aside>${i?`本步属于首动 ${branch(z.first)}，该分支已走 ${spent(z.first).filter(x=>x.at<=i).length} 步。`:'色带每一格是一次搜索转移，颜色表示它归属的首动。'}</aside>`;
 tree(z,s);pending();verdict();tries();
 $('raw').innerHTML='<pre>'+esc(JSON.stringify({events:d.events.filter(e=>e.at===i),before:s,after:i?p:null,hand:s.hand.map(t=>d.cards[t]),menu:s.menu.map(t=>d.actions[t])},null,2))+'</pre>';
}
function tree(z,s){
 const parent=z.parent||0,seq=path(i),prev=z.attempt;
 let story=i?(prev.start===i?`尝试 ${z.n} 从队首取出码 ${z.code}，${parent?`直接恢复 t${parent} 后的前缀，省去重打 ${z.depth-1} 步。`:'从原始手牌重新分支。'}${prev.ref?'这是首条参考路线。':''}`:`沿 t${parent} 后的排序首项直走，仍是尝试 ${z.n}。`):'按组合优先级排好合法首动，依次放到队尾。取出一项后沿最高优先级直走，其余合法兄弟按顺序排到队尾，直到遇到停止条件。';
 if(z.stop)story+=' '+(z.stop.why.startsWith('budget')?'本条中断，尚未对新菜单排序。':z.queue.length?`本条已停，队首下一项来自 ${z.queue[0][0]?'t'+z.queue[0][0]:'根'}。`:'队列已空。');
 const line=t=>`<div class="path">${go(0,'根',!t?'on':'')}${path(t).map(j=>`<span class="hint">›</span>${go(j,'t'+j+' '+label(j),j===i?'on':'')}`).join('')}</div>`;
 let x=d.u[parent],bid=x.combo,order=bid.order;
 const status=(p,j)=>{
  let dest=d.u[p].children[j],q=z.queue.findIndex(([a,b])=>p===a&&j===b);
  if(dest&&dest<=i)return go(dest,(dest===i?'当前 ':'已走 ')+'t'+dest,dest===i?'on':'');
  if(q>=0)return `排队 ${q+1}`;
  if(z.held.some(([a,b])=>a===p&&b===j))return '限额未入队';
  if(z.direct?.[0]===p&&z.direct[1]===j)return '下一步直走';
  return '尚未分配';
 };
 let ts=order.map(j=>{
  let at=d.u[parent].children[j];
  return row([`<code>${j}</code>　${describe(s,j,true)}`,status(parent,j),at?go(at,'t'+at+(at>i?' · 回顾':'')):'—'],j===z.code?'focus':at&&at<i?'past':'');
 });
 const chain=seq.slice(0,-1).map((t,n)=>`<div class="path" style="padding-left:${n*9}px">${go(t,'t'+t+' '+label(t))} <span class="hint">↳</span> ${(d.u[t].combo?.order||[]).map(j=>{let a=d.u[t].children[j];return a?go(a,j+' '+label(a)+(a>i?' · 后续':''),seq.includes(a)?'on':''):tag(j+' '+describe(after(t),j)+' · '+status(t,j))}).join(' ')}</div>`);
 $('tree').innerHTML=`<div class="spread"><h2>分支树 · ${i?'当前路径':'根菜单'}</h2><span class="hint">沿父节点还原，同一路线的转移编号可以不连续</span></div>${line(i)}
 <p class="muted">${story}</p><details class="thin" id="anc"><summary>展开父路径与各层兄弟</summary>${chain.join('')||'<small>根节点没有更早的父路径。</small>'}</details>
 <div class="thin">${table(['从 '+(parent?'t'+parent:'根')+' 分出的合法动作','当前截面','全程定位'],ts)}</div>`;
 const pot=new Map(bid.potions);
 const offers=order.map((j,h)=>{
  const a=bid.cards.findIndex(v=>v[0]===j),chosen=a>=0&&!!(bid.mask&(1<<a));
  return row([h+1,`${j}　${describe(s,j)}`,pot.has(j)?'药 '+pot.get(j):bid.base[j],chosen?'入选':'—',`<b class="num">${bid.ranks[j]}</b>`],z.code===j?'focus':'');
 });
 $('offers').innerHTML=`<div class="spread"><h2>本步采用的排序</h2>${tag('组合值 '+bid.value,'win')}</div><small>${parent?'t'+parent+' 后':'根'}　价格 ${bid.price} · 缺口 ${bid.gap} · 子集掩码 ${bid.mask}</small>
 ${table(['序','码与动作','初值','组合','优先级'],offers)}
 <p class="hint">优先级降序，同分按当时菜单码升序。子集同值保留先枚举者。出队的动作可以低于首项。此处没有终点评分。</p>
 <aside>${i===d.stats.steps?(d.score?'所有主搜索转移已结束，批量评分见下方。':'没有完整候选，转入独立条件报价。'):'截至此处，只有组合建议和已形成的候选，终评尚未进行。'}</aside>`;
}
function pending(){
 let z=d.u[i],list=mode==='queue'?z.queue:z.held;
 const rest=z.stop?.why.startsWith('budget');
 let head=z.direct?`下一步直走　${describe(after(i),z.direct[1])}`:rest?`当前截断　${after(i).menu.map((_,j)=>describe(after(i),j)).join(' / ')}。这一整处计 1。`:'本步没有正在直走的下一条边。';
 const listing=list.map(([p,j],id)=>{
  if(!keep(p,j))return '';
  return row([id+1,go(p,p?'t'+p:'根'),`<code>${[...d.u[p].path,j].join(' ')}</code>`,describe(after(p),j)]);
 }).filter(Boolean);
 $('pending').innerHTML=`<div class="spread"><h2>剩余前沿</h2><div class="row"><button class="smallbtn ${mode==='queue'?'on':''}" data-mode="queue">队列 ${z.queue.length}</button><button class="smallbtn ${mode==='held'?'on':''}" data-mode="held">未入队 ${z.held.length}</button></div></div>
 <p class="thin">${head}</p>
 ${listing.length?table([mode==='queue'?'队位':'序号','父节点','完整前缀及码','待试动作'],listing):'<div class="call">当前没有符合筛选的条目。</div>'}
 <p class="hint">${filter>=0?'已筛选，序号保留全局位置。':''}最后的 budget_frontiers = 排队 ${d.u.at(-1).queue.length} + 限额未入队 ${d.u.at(-1).held.length} + 中断 ${d.stats.stops.budget||0} = ${d.stats.budget_frontiers}。屏障与候选去重单列。</p>`;
}
function verdict(){
 let sc=d.score,c=d.commit,h=d.local?.head,pp=d.prices,z=d.u[i],final=d.final;
 let values=h?table(['入围','C 分数','距最高','局部头 F','判定'],h.eligible.map((j,m)=>row([go(d.ids[j],'#'+j),num(sc.values[j],6),num(sc.values[sc.best]-sc.values[j],6),num(h.f[m],7),j===c.id?'提交':'保留比较'],c.id===j?'focus':''))):'';
 let quotes=pp?table(['条件首动','样本 1','样本 2','均值'],pp.codes.map((j,m)=>row([branch(j),...pp.samples[m].map(v=>num(v,6)),num(pp.values[m],6)],j===c.path[0]?'focus':''))):'';
 const lead=d.u[final];
 let msg=sc?`主候选 ${d.ids.length} 条，评分事件 E${sc.event_id}。${sc.rows?'最高 #'+sc.best+'，回顾分 '+num(sc.values[sc.best],6)+'。':'两个终局都直接取结算 HP，平分保留较早的 #0。'}`:'主搜索没有可评分的完整路线。';
 if(h)msg+=` E${d.local.event_id} 在最高分 0.5 内复选，H 边为空。按 F、原分、较早序号依次择优，${d.local.old===c.id?'保留':'改选'} #${c.id}。`;
 if(pp)msg+=` E${pp.event_id} ${key==='CP'?'用 64 与基线 52.270351 比，超过 1 点才覆盖。':key==='DP'?'铁斩波高于基线 2.466839 点，超过 1 点门槛。':'与基线并列，未超过 1 点，保留喝药。'}`;
 $('verdict').innerHTML=`<div class="spread heading"><h2>事后复盘 · ${c.id==null?'提交首动':'提交 #'+c.id}</h2>${tag('E'+c.event_id+' · 主搜索结束后','win')}</div>
 <div class="path">${path(final).map(t=>go(t,'t'+t+' '+label(t),path(i).includes(t)?'on':'')).join('<span>→</span>')}<code>${c.path.join(' ')}</code></div>
 <p class="thin">${msg}</p>${values}${quotes}<aside><b>整战回执 · 事后对照</b>　${d.retrospective.win?'胜利':'战败'}，结算 ${d.retrospective.hp} HP，耗药 ${d.retrospective.potions}。${key[0]==='B'?'同一入口，P 战败，W-48 以 47 HP 获胜。后续回合也受预算影响，无法单独归因于这次末选。':key[0]==='C'?'两版均以 64 HP 获胜。W-48 喝药后在决策 5 重新规划，再执行 1 2 1 0。':'整战结果没有进入排序。'}</aside><hr class="rule">
 <div class="timing">${[['原生转移',d.stats.steps],['尝试',d.tries.length],['终点合并',d.stats.duplicates],['同值仍保留¹',d.stats.uncertain_kept],['主 C 前向 / 行',(sc?.forwards||0)+' / '+(sc?.rows||0)],['条件样本',pp?.rows||0],['条件 C 前向',pp?.forwards||0],['实战执行',c.path.length]].map(([x,y])=>`<span><small>${x}</small><b class="num">${y}</b></span>`).join('')}</div><small>¹ 指编码终点相同且未通过精确合并的入表项。实战执行只计本次提交。各计数均为本根全程值。</small>`;
}
function tries(){
 const ts=d.tries.filter(x=>keep(x.parent,x.code));
 const lines=ts.map(x=>{
  const id=x.id,j=x.end,t=d.u[j],s=x.stop;
  return row([go(j,'试 '+x.n),`<code class="nowrap">${x.start}–${j}</code>`,x.parent?go(x.parent,'t'+x.parent):'根',
  `<span class="nowrap">${branch(t.first)}</span>`,`<code class="nowrap">${t.path.join(' ')}</code><small>${path(j).map(a=>label(a)).join(' → ')}</small>`,
  tag(stopName[s.why],s.why==='C'?'':s.why==='terminal'?'win':'warn'),id==null?'—':'#'+id+(t.ambiguous?' *':''),id==null?'—':num(d.score.values[id],6),id!=null&&id===d.commit.id?'提交':id!=null&&id===d.score.best?'最高':j>i?'尚未到达':''],i>=x.start&&i<=j?'focus':'',j);
 });
 $('tries').innerHTML=`<div class="spread thin"><small>${ts.length} / ${d.tries.length} 条 · 路径含恢复的前缀，计费只看本段新转移。星号表示终点同值仍保留。</small><button id="showall" class="smallbtn">${all?'收起长表':'展开全部行'}</button></div>
 ${table(['尝试','新转移','恢复','首动','整条路线','停止','入表','回顾分','备注'],lines,all?'full':'')}`;
}
function compare(){
 let ks=Object.keys(docs).filter(k=>k[0]===key[0]).sort((a,b)=>a.length-b.length),r=[];
 for(let k of ks){
  let g=docs[k],xs=[48,96,144,192,240,288,336,g.stats.steps];
  for(let t of new Set(xs.filter(x=>x<=g.stats.steps))){
   let u=g.u[t],ls=g.u.slice(1,t+1);
   r.push(row([`<button class="smallbtn" data-which="${k}" data-t="${t}">${arm(k)} · t${t}</button>`,g.order.map(j=>ls.filter(y=>y.first===j).length).join(' / '),u.n,u.formed,u.queue.length,u.held.length,u.stop?stopName[u.stop.why]:'扩展中'],k===key&&t===g.stats.steps?'focus':''));
  }
 }
 $('cross').innerHTML=`<p class="hint thin">按首动菜单码 ${d.order.join(' / ')} 依次列出转移。行末为相应步骤结束时的状态。${key[0]==='A'?'加宽首 192 次转移相同。':ks.length>1?'W-48 为独立复演。前 48 条已走的边相同，但队列限额导致待办不同。':''}</p>${table(['版本与截面','各首动累计转移','尝试','入表','排队','未入队','该步状态'],r,'full')}`;
}
document.addEventListener('click',e=>{
 let el=e.target.closest('button,[data-go]');if(!el||el.disabled)return;
 let x=el.dataset;
 if(x.key)choose(x.key);
 else if(x.which){choose(x.which);seek(+x.t);$('transport').scrollIntoView()}
 else if(x.go!=null){seek(+x.go);if(!el.closest('#transport'))$('transport').scrollIntoView()}
 else if(x.filter!=null)change(+x.filter===filter?-1:+x.filter);
 else if(x.mode){mode=x.mode;pending()}
 else if(el.id==='prev')shift(-1);else if(el.id==='next')shift(1);
 else if(el.id==='showall'){all=!all;tries()}
});
$('filter').onchange=e=>change(+e.target.value);
$('pos').onchange=e=>seek(e.target.value);
$('pos').onkeydown=e=>{if(e.key==='Enter'){seek(e.target.value);e.target.blur()}};
$('slider').oninput=e=>seek(e.target.value,false);
document.addEventListener('keydown',e=>{if(['INPUT','SELECT'].includes(e.target.tagName))return;if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();shift(e.key==='ArrowLeft'?-1:1)}});
choose('AP');
