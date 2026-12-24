// Executed in a disposable local copy, never in the deliverable.
(function(){
 const checks=[],errors=[];
 window.addEventListener('error',e=>errors.push(e.message));
 function ok(value,msg){if(!value)throw Error(msg);checks.push(msg)}
 function click(selector){const el=document.querySelector(selector);if(!el)throw Error('Missing '+selector);el.click()}
 function move(n){$('slider').value=n;$('slider').dispatchEvent(new Event('input',{bubbles:true}))}
 function outcome(v){const m=document.createElement('pre');m.id='check';m.textContent=JSON.stringify(v);document.body.replaceChildren(m)}
 try{
  ok(key==='AP'&&i===0&&document.querySelectorAll('.card').length===5,'Opening hand');
  ok($('budget').innerText.includes('116')&&$('board').innerText.includes('愤怒'),'Budget');
  click('#next');ok(i===1&&$('board').innerText.includes('码 4'),'Next');
  click('#prev');ok(i===0,'Back');
  let total=0,queue=0,filters=0;
  const samples=[];
  for(const k of ['AP','ARef','BP','BW48','CP','CW48','DP']){
   click('#tabs [data-key="'+k[0]+'P"]');
   if(k!==key)click('#heading [data-key="'+k+'"]');
   ok(key===k&&d.stats.steps===+$('slider').max,k+' controls');
   const allRows=d.tries.length;
   for(const n of [...new Set([0,1,5,13,Math.floor(d.stats.steps/2),...highlights[k].map(z=>z[0]),d.stats.steps])]){
    move(n);
    ok(i===n&&+$('pos').value===n&&$('tries').querySelectorAll('tbody tr').length===allRows,k+' t'+n);
    ok(document.body.scrollWidth<=innerWidth+1,k+' viewport '+n);
   }
   for(const z of d.u.slice(1)){
    total++;
    if(!label(z.at)||!path(z.at).length||!after(z.parent))throw Error('decode '+z.at);
    if(z.queue.length!==z.size+d.events.filter(e=>e.type==='push'&&e.at===z.at).length)throw Error('q '+z.at);
   }
   const end=d.u.at(-1);queue+=end.queue.length;
   ok($('pending').querySelectorAll('tbody tr').length===end.queue.length,k+' queue');
   click('[data-mode="held"]');
   ok($('pending').querySelectorAll('tbody tr').length===end.held.length,k+' held');
   click('[data-mode="queue"]');
   for(const j of d.order){
    click('[data-filter="'+j+'"]');
    if(filter!==j||d.u[i].first!==j)throw Error('filter '+k);
    move(d.stats.steps);
    if(d.u[i].first!==j||$('tries').querySelectorAll('tbody tr').length!==d.tries.filter(a=>d.u[a.end].first===j).length)throw Error('filtered rows '+k);
    filters++;
   }
   $('filter').value='-1';$('filter').dispatchEvent(new Event('change'));
   click('#marks .primary');ok(i===d.final&&filter===-1,k+' submit');
   click('#showall');ok(!!document.querySelector('#tries .full'),k+' full table');click('#showall');
   click('#anc summary');ok($('anc').open,k+' parents');
   if(k==='BW48'){
    move(7);if(!$('board').innerText.includes('心灵腐化'))throw Error('choice translation');
   }
   if(k==='CP'){
    click('#marks [data-go="132"]');ok(i===132&&$('board').innerText.includes('64')&&$('board').innerText.includes('踩踏'),'First win');
   }
   if(k==='BP'){
    move(139);ok($('board').innerText.includes('心灵腐化')&&$('verdict').innerText.includes('0.0555969'),'B decision');
    click('#cross [data-which="BW48"]');ok(key==='BW48'&&i===48&&d.u[i].held.length===17,'Low-dose switch');
   }
   samples.push([k,allRows]);
  }
  ok(!document.querySelector('script[src],img[src],link[href],iframe')&&!performance.getEntriesByType('resource').length,'No external load');
  if(errors.length)throw Error(errors.join(' / '));
  outcome({ok:true,total,queue,filters,tests:checks.length,width:innerWidth,samples});
 }catch(e){outcome({ok:false,last:checks.slice(-1),errors,error:String(e),line:String(e.stack).split('\n')[1]?.split(':').slice(-2)})}
})();
