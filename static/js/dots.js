document.addEventListener('DOMContentLoaded', () => {
    const reportLink = document.querySelector('[data-report-link]');
    if (reportLink) {
        const zone = Intl.DateTimeFormat().resolvedOptions().timeZone;
        if (zone) {
            const destination = new URL(reportLink.href);
            destination.searchParams.set('tz', zone);
            reportLink.href = destination.href;
        }
    }
    const loading = document.querySelector('[data-navigation-loading]');
    const navigation = document.querySelector('[data-loading-navigation]');
    let loadingDelay;
    function showLoadingIfSlow() {
        if (!loading) return;
        clearTimeout(loadingDelay);
        loadingDelay = setTimeout(() => { loading.hidden = false; }, 250);
    }
    function resetLoading() {
        clearTimeout(loadingDelay);
        if (loading) loading.hidden = true;
    }
    if (navigation) {
        navigation.addEventListener('click', event => {
            const link = event.target.closest('a[href]');
            if (!link || event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey ||
                event.shiftKey || event.altKey || link.href === window.location.href) return;
            showLoadingIfSlow();
        });
        window.addEventListener('pagehide', resetLoading);
        window.addEventListener('keydown', event => {
            if (event.key === 'Escape') resetLoading();
        });
    }

    const dashboardLink = document.querySelector('[data-dashboard-link]');
    if (dashboardLink) {
        const zone = Intl.DateTimeFormat().resolvedOptions().timeZone;
        const zoneParam = zone ? 'tz' : 'offset';
        const zoneValue = zone || new Date().getTimezoneOffset();
        const destination = new URL(dashboardLink.href);
        destination.searchParams.set(zoneParam, zoneValue);
        dashboardLink.href = destination.href;

        const localPage = location.pathname.startsWith('/dots/') || location.pathname.startsWith('/food/') || location.pathname.startsWith('/gym/');
        if (localPage && document.querySelector('main').dataset.zone !== zone &&
            !new URL(location.href).searchParams.has('offset') &&
            !new URL(location.href).searchParams.has('tz')) {
            const current = new URL(window.location.href);
            current.searchParams.set(zoneParam, zoneValue);
            showLoadingIfSlow();
            window.location.replace(current.href);
            return;
        }
    }

    const privateContent = document.querySelector('[data-private-history]');
    if (privateContent) {
        window.addEventListener('pagehide', event => {
            if (event.persisted) privateContent.style.visibility = 'hidden';
        });
        window.addEventListener('pageshow', event => {
            if (event.persisted) {
                showLoadingIfSlow();
                window.location.reload();
            }
        });
    }

});

document.querySelectorAll('.add-item').forEach(button => {
    button.addEventListener('click', () => {
        const list = button.previousElementSibling;
        const item = list.firstElementChild.cloneNode();
        item.value = '';
        list.append(item);
        button.disabled = list.children.length >= 100;
        item.focus();
    });
});
const checklist = document.getElementById('dot-checklist');
if (checklist) {
    const form = checklist.querySelector('form');
    const destination = form.getAttribute('action');
    const boxes = [...form.querySelectorAll('[name=checked]')];
    const alertBox = form.querySelector('[role=alert]');
    const rate = form.elements.namedItem('rate');
    if (rate) {
        const total = document.getElementById('dot-earned');
        rate.addEventListener('input', () => {
            const cents = Math.round(rate.valueAsNumber * 100);
            const earned = Math.round(cents * Number(rate.dataset.seconds) / 3600);
            total.textContent = rate.validity.valid ? '$' + (earned / 100).toFixed(2) : '—';
        });
    }
    const count = () => {
        if (!boxes.length) return;
        form.querySelector('output').textContent =
            boxes.filter(box => box.checked).length + ' of ' + boxes.length + ' items';
    };
    let saving = Promise.resolve();
    function saveDraft() {
        count();
        const data = new FormData(form);
        data.set('action','draft');
        saving = saving.then(async () => {
            const response = await fetch(destination, {method:'POST',body:data,keepalive:true});
            if (response.status !== 204) throw new Error();
            alertBox.textContent = '';
        }).catch(() => { alertBox.textContent = 'Checks not saved. Try again before closing.'; });
    }
    boxes.forEach(box => box.addEventListener('change',saveDraft));
    async function closeList() {
        await saving;
        if (alertBox.textContent) return;
        checklist.close();
        history.replaceState(null,'',destination);
    }
    checklist.addEventListener('cancel', event => { event.preventDefault(); closeList(); });
    document.getElementById('close-list').addEventListener('click',closeList);
    form.addEventListener('submit', () => { form.querySelector('[type=submit]').disabled = true; });
    count();
    checklist.showModal();
}
