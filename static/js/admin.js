const live = document.getElementById('live');
function paused() {
  return document.hidden || live.contains(document.activeElement) || live.querySelector('details[open]') ||
    live.querySelector('input').value !== live.querySelector('input').defaultValue ||
    live.querySelector('select').selectedIndex !== [...live.querySelectorAll('option')].findIndex(o=>o.defaultSelected);
}
let busy=false;
setInterval(async () => {
  if (busy || paused()) return;
  busy=true;
  try {
    const response=await fetch('/admin/live'+location.search,{cache:'no-store',redirect:'error'});
    if (!response.ok) throw Error();
    const html=await response.text();
    if (!paused()) live.innerHTML=html;
  } catch {document.getElementById('refresh-state').textContent='Refresh failed · Reload';}
  finally {busy=false;}
},10000);