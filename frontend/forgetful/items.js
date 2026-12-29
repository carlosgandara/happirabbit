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

function countContent(content) {
    const kind = content.form.elements.kind.value;
    const note = ['note', 'person', 'auto'].includes(kind);
    const limit = Number(note ? content.dataset.noteLimit : content.dataset.otherLimit);
    // The browser normalizes textarea newlines to LF. Count Unicode code points as Python does.
    const count = Array.from(content.value.trim()).length;
    const excess = count - limit;
    const error = excess > 0 ? `Remove ${excess.toLocaleString()} ${excess === 1 ? 'character' : 'characters'} to save.` : '';
    content.setCustomValidity(error);
    content.form.querySelector('[data-count]').textContent =
        `${count.toLocaleString()} / ${limit.toLocaleString()} characters ${error}`;
}

document.addEventListener('input', event => {
    if (event.target.matches('textarea[data-note-limit]')) countContent(event.target);
});

function showFields(form) {
    const person = form.elements.kind.value === 'person';
    form.querySelectorAll('[data-person]').forEach(group => {
        group.hidden = !person;
        group.querySelectorAll('input,select').forEach(field => field.disabled = !person);
    });
    const content = form.elements.content;
    countContent(content);
    content.required = !person;
    content.rows = person ? 2 : 5;
    content.placeholder = person ? 'Anything else to remember' : 'Link, number, address or note';
    form.querySelector('[data-content-label]').textContent = person ? 'Notes' : 'Content';
    const date = form.elements.met_on;
    if (person && form.elements.action.value === 'create' && !date.dataset.initialized) {
        const now = new Date();
        date.value = new Date(now.getTime() - now.getTimezoneOffset()*60000).toISOString().slice(0,10);
        date.dataset.initialized = 'true';
    }
}

document.addEventListener('change', event => {
    if (event.target.name === 'kind') showFields(event.target.form);
});

const picker = document.getElementById('person-faces');
let faceTrigger;
document.addEventListener('click', async event => {
    const button = event.target.closest('button,a');
    if (!button) return;
    if (button.hasAttribute('data-close')) return button.closest('dialog').close();
    if (button.hasAttribute('data-face-open')) {
        faceTrigger = button;
        for (const option of picker.querySelectorAll('[data-face]')) {
            option.setAttribute('aria-pressed', String(option.dataset.face === button.form.elements.emoji.value));
        }
        picker.showModal();
        picker.querySelector('[aria-pressed=true]')?.focus();
        return;
    }
    if (button.dataset.face && faceTrigger) {
        faceTrigger.form.elements.emoji.value = button.dataset.face;
        faceTrigger.replaceChildren(button.querySelector('svg').cloneNode(true));
        picker.close();
        return;
    }
    if (button.dataset.open) {
        pending?.abort();
        const dialog = document.getElementById(button.dataset.open);
        const form = dialog.querySelector('form');
        if (form?.elements.kind) {
            if (dialog.id === 'edit0' && finder.querySelector('[aria-pressed=true]').value === 'person') {
                form.elements.kind.value = 'person';
            }
            showFields(form);
        }
        return dialog.showModal();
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
