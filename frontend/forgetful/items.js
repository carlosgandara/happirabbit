const finder = document.querySelector('#finder');
const feedback = document.querySelector('#feedback');
let waiting, pending, debounce;

function notify(message) {
    feedback.textContent = message;
    clearTimeout(waiting);
    waiting = setTimeout(() => feedback.textContent = '', 3000);
}

function refresh() {
    clearTimeout(debounce);
    pending?.abort();
    pending = new AbortController();
    const signal = pending.signal;
    const data = new FormData(finder);
    data.set('category', finder.querySelector('[aria-pressed=true]').value);
    debounce = setTimeout(async () => {
        try {
            const response = await fetch(location.pathname, {method:'POST', body:data, signal});
            if (!response.ok || response.redirected) throw new Error();
            const page = new DOMParser().parseFromString(await response.text(), 'text/html');
            if (!signal.aborted) document.querySelector('#results').replaceWith(page.querySelector('#results'));
        } catch {
            if (!signal.aborted) notify('Search failed. Reload and try again.');
        }
    }, 180);
}
finder.elements.q.addEventListener('input', refresh);
finder.addEventListener('submit', event => {
    event.preventDefault();
    if (event.submitter?.name === 'category') {
        finder.querySelectorAll('[name=category]').forEach(button =>
            button.setAttribute('aria-pressed', String(button === event.submitter)));
    }
    refresh();
});

document.addEventListener('click', async event => {
    const button = event.target.closest('button,a');
    if (!button) return;
    if (button.hasAttribute('data-close')) return button.closest('dialog').close();
    if (button.dataset.open) {
        pending?.abort();
        return document.getElementById(button.dataset.open).showModal();
    }
    if (!button.dataset.use) return;
    const value = button.closest('article').querySelector('.value');
    if (button.hasAttribute('data-copy')) {
        try {
            await navigator.clipboard.writeText(value.textContent);
            notify('Copied');
        } catch {
            value.classList.add('full');
            window.getSelection().selectAllChildren(value);
            notify('Text selected. Use your device’s Copy command.');
            return;
        }
    }
    if (button.hasAttribute('data-expand')) {
        const open = value.classList.toggle('full');
        button.textContent = open ? 'Less' : 'View';
        button.setAttribute('aria-expanded', String(open));
        if (!open) return;
    }
    const data = new FormData(finder);
    data.delete('q');
    data.set('action', 'use');
    data.set('id', button.dataset.use);
    try {
        const result = await fetch(location.pathname, {method:'POST', body:data, keepalive:true});
        if (result.status !== 204) throw new Error();
    } catch {
        notify('Recent items could not be updated.');
    }
});
