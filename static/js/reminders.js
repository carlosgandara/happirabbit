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

        const localPage = location.pathname.startsWith('/reminders/');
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

const cadence = document.getElementById('cadence');
if (cadence) {
    const interval = document.getElementById('interval');
    const weekdays = document.getElementById('weekdays');
    const choices = [...weekdays.querySelectorAll('input')];
    const when = cadence.form.elements.when;
    const names = ['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'];
    let picked = choices.some(box => box.checked);
    function describe() {
        const selected = choices.filter(box => box.checked).map(box => names[box.value]);
        choices[0].setCustomValidity(selected.length ? '' : 'Choose at least one weekday.');
        weekdays.querySelector('output').textContent = selected.length
            ? 'Repeats every ' + new Intl.ListFormat('en').format(selected) + '.'
            : 'Choose at least one weekday.';
    }
    weekdays.addEventListener('change', () => { picked = true; describe(); });
    when.addEventListener('change', showInterval);
    function showInterval() {
        weekdays.hidden = weekdays.disabled = cadence.value !== 'weekly';
        if (!weekdays.hidden) {
            if (!picked && when.value) {
                const index = (new Date(when.value).getDay() + 6) % 7;
                choices.forEach((box, i) => { box.checked = i === index; });
            }
            describe();
        }
        interval.hidden = cadence.value !== 'custom';
        interval.querySelector('input').disabled = interval.hidden;
    }
    cadence.addEventListener('change', showInterval);
    showInterval();
}

const trigger = document.getElementById('choose-rabbit');
if (trigger) {
    const picker = document.getElementById('rabbit-picker');
    trigger.addEventListener('click', () => {
        picker.showModal();
        picker.querySelector('[aria-pressed="true"]').focus();
    });
    picker.querySelector('[aria-label="Close"]').addEventListener('click', () => picker.close());
    picker.querySelectorAll('[data-icon]').forEach(choice => {
        choice.addEventListener('click', () => {
            trigger.form.elements.icon.value = choice.dataset.icon;
            trigger.replaceChildren(choice.querySelector('svg').cloneNode(true));
            trigger.setAttribute('aria-label', 'Choose icon, ' + choice.title);
            picker.querySelector('[aria-pressed="true"]').setAttribute('aria-pressed', 'false');
            choice.setAttribute('aria-pressed', 'true');
            picker.close();
        });
    });
}
