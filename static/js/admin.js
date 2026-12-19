const live = document.getElementById('live');
function paused() {
  return document.hidden || live.contains(document.activeElement) || live.querySelector('details[open]') ||
    live.querySelector('input').value !== live.querySelector('input').defaultValue ||
    live.querySelector('select').selectedIndex !== [...live.querySelectorAll('option')].findIndex(o=>o.defaultSelected);
}
let busy=false, lastInput=Date.now();
function resume() {
  const idle = Date.now() - lastInput >= 60000;
  lastInput=Date.now();
  if (idle) refresh();
}
for (const name of ['pointerdown','keydown','scroll','focus','pointermove']) {
  window.addEventListener(name,resume,{passive:true});
}
document.addEventListener('visibilitychange', () => { if (!document.hidden) resume(); });
async function refresh() {
  if (busy || paused() || Date.now() - lastInput >= 60000) return;
  busy=true;
  try {
    const response=await fetch('/admin/live'+location.search,{cache:'no-store',redirect:'error'});
    if (!response.ok) throw Error();
    const html=await response.text();
    if (!paused()) live.innerHTML=html;
  } catch {document.getElementById('refresh-state').textContent='Refresh failed · Reload';}
  finally {busy=false;}
}
setInterval(refresh,30000);