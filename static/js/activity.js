(() => {
  const meta = document.querySelector('meta[name="event-page"]');
  if (!meta) return;
  const controls = document.getElementById('control-names');
  const csrf = document.querySelector('meta[name="csrf-token"]').content;
  let lastInput = Date.now(), previous = Date.now(), pending = 0, errors = 0;
  const visible = () => !document.hidden && document.hasFocus();
  function tick() {
    const now = Date.now();
    if (visible() && now - lastInput < 60000) pending += Math.min(Math.max(now - previous, 0), 16000);
    previous = now;
  }
  const events = [];
  function flush() {
    if (!events.length) return;
    const batch = events.splice(0);
    fetch('/interaction', {method:'POST', keepalive:true, redirect:'error',
      headers:{'Content-Type':'application/json','X-CSRF-Token':csrf},
      body:JSON.stringify({page:meta.content, events:batch})
    }).catch(() => {});
  }
  function send(action, extra = {}) {
    if (controls) tick();
    const seconds = Math.min(action === 'Active' ? 60 : 20, Math.floor(pending / 1000));
    pending -= seconds * 1000;
    events.push({action, seconds, ...extra});
    if (events.length >= 10 || Object.keys(extra).length) flush();
  }
  window.addEventListener('error', event => {
    if (++errors > 5) return;
    const file = (event.filename || '').split('?')[0].split('/').pop();
    send(event.message ? 'Browser error' : 'Resource failed',{file,line:event.lineno || 0});
  },true);
  window.addEventListener('unhandledrejection', () => {if (++errors<=5) { send('Unhandled promise'); flush(); }});
  if (!controls) return;
  const allowed = new Set(JSON.parse(controls.textContent));
  ['keydown','scroll','pointerdown','pointermove','focus'].forEach(name =>
    window.addEventListener(name, () => { lastInput = Date.now(); }, {passive:true}));
  document.addEventListener('click', e => {
    const node = e.target.closest('button,a,input,select,summary,textarea,[role=button],.color-square');
    if (!node) {send('Control');return;}
    let label = node.dataset.track || '';
    if (node.closest('.color-square')) label = 'Activity tile';
    else if (node.closest('.dot-tap')) label = 'Record dot';
    else if (node.closest('[onclick*="showModal"]') && node.closest('article')) label = 'Log goal';
    else if (!label) label = (node.getAttribute('aria-label') || node.textContent).trim();
    if (!allowed.has(label)) label = node.type === 'checkbox' ? 'Checkbox' :
       ({A:'Link',BUTTON:'Button',SELECT:'Select',SUMMARY:'More'})[node.tagName] || 'Field';
    send(label);
  }, true);
  setInterval(tick, 15000);
  setInterval(leave, 60000);
  let lastActive = -Infinity;
  function leave() {
    if (pending >= 1000 && Date.now() - lastActive >= 60000) {
      lastActive = Date.now();
      send('Active');
    }
    flush();
  }
  document.addEventListener('visibilitychange', () => {
    previous=Date.now();
    if (document.hidden) leave();
  });
  window.addEventListener('pagehide', () => { tick(); leave(); });
})();
