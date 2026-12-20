// Exercise the real browser scripts against a simulated clock without network access.
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const test = require('node:test');

function screen(script, analytics=true) {
  let now = 0;
  const calls = [], intervals = [], events = {};
  const listen = (key, fn) => { (events[key] ??= []).push(fn); };
  const fire = (name, event) => (events[name] || []).forEach(fn => fn(event));
  const element = {
    addEventListener() {}, closest() {}, querySelectorAll: key => key==='option' ? [{defaultSelected:true}] : [],
    textContent: '[]', contains: () => false,
    querySelector: selector => selector === 'details[open]' ? null :
      {selectedIndex:0, options:[{defaultSelected:true}]}
  };
  const document = {
    addEventListener:listen, hasFocus:()=>true, getElementById:id=>id==="control-names" && !analytics ? null : element,
    querySelector:key=>key.startsWith('meta') || key==='.color-grid' ? element : null
  };
  vm.runInNewContext(fs.readFileSync('static/js/'+script+'.js','utf8'), {
    document, window:{addEventListener:listen}, location:{search:''},
    Date:{now:()=>now}, setInterval:(fn,ms)=>intervals.push({fn,ms}),
    fetch:async (url,opts)=>{
      calls.push({url, body:opts && opts.body});
      return {ok:true, json:async()=>({active:false}), text:async()=>''};
    }
  });
  fire('DOMContentLoaded');
  async function advance(seconds) {
    await new Promise(setImmediate);
    for(let i=0;i<seconds;i++){
      now+=1000;
      for(const {fn,ms} of intervals) if(now%ms===0) await fn();
    }
  }
  return {calls,fire,advance,document};
}

test('timer and admin stop idle traffic and resume on input',async()=>{
  for(const [script,count] of [['app',2],['admin',1]]){
    const page=screen(script);
    await page.advance(600);
    assert.equal(page.calls.length,count,script);
    await page.advance(600);
    assert.equal(page.calls.length,count,script+' idle requests');
    page.fire('keydown');
    assert.equal(page.calls.length,count+1);
    page.document.hidden=true;
    await page.advance(120);
    assert.equal(page.calls.length,count+1);
  }
});

test('routine clicks batch, errors and page exit flush immediately',async()=>{
  const page=screen('activity');
  const click=()=>page.fire('click',{target:{closest:()=>null}});
  click(); click();
  assert.equal(page.calls.length,0);
  await page.advance(60);
  assert.equal(page.calls.length,1);
  assert.equal(JSON.parse(page.calls[0].body).events.filter(e=>e.action==='Control').length,2);
  page.fire('error',{message:'error'});
  assert.equal(page.calls.length,2);
  click();
  page.fire('pagehide');
  assert.equal(page.calls.length,3);
  await page.advance(600);
  assert.equal(page.calls.length,3);
});

test('ten minutes of regular use stay within the per-tab request budgets',async()=>{
  for(const [script,budget] of [['app',21],['admin',20],['activity',10]]){
    const page=screen(script);
    for(let i=0;i<60;i++){
      page.fire('keydown');
      await page.advance(10);
    }
    assert.equal(page.calls.length,budget,script);
    if(script==='activity'){
      for(const request of page.calls){
        const times=JSON.parse(request.body).events.filter(e=>e.action==='Active');
        assert.deepEqual(times.map(e=>e.seconds),[60]);
      }
    }
  }
});

test('paused analytics sends only errors, without active time',async()=>{
  const page=screen('activity',false);
  for(let i=0;i<100;i++){
    page.fire('click',{target:{closest:()=>null}});
    page.fire('keydown');
    await page.advance(6);
  }
  page.fire('pagehide');
  assert.equal(page.calls.length,0);
  page.fire('error',{message:'test'});
  assert.equal(page.calls.length,1);
  const events=JSON.parse(page.calls[0].body).events;
  assert.equal(events.length,1);
  assert.equal(events[0].action,'Browser error');
  assert.equal(events[0].seconds,0);
});

test('checklist draft and close use the URL even with a named action input',async()=>{
  const handlers={}, paths=[];
  const listen=(name,fn)=>{handlers[name]=fn;};
  const box={checked:true,addEventListener:listen};
  const form={
    action:{name:'action',value:'finish'},
    getAttribute:key=>key==='action'?'/dots/':null,
    elements:{namedItem:()=>null},querySelectorAll:()=>[box],
    querySelector:()=>({}),addEventListener:listen
  };
  const dialog={querySelector:()=>form,addEventListener:listen,showModal(){},close(){}};
  vm.runInNewContext(fs.readFileSync('static/js/dots.js','utf8'),{
    document:{addEventListener(){},querySelectorAll:()=>[],
      getElementById:id=>id==='dot-checklist'?dialog:{addEventListener:listen}},
    FormData:class {set(key,value){assert.equal(key,'action');assert.equal(value,'draft');}},
    fetch:async path=>{paths.push(path);return {status:204};},
    history:{replaceState:(_,title,path)=>paths.push(path)}
  });
  handlers.change();
  await handlers.click();
  assert.deepEqual(paths,['/dots/','/dots/']);
});
