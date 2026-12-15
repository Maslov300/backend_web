const lab9 = document.querySelector('.lab9');
const api = lab9.dataset.api;
const cards = document.querySelector('#lab9-cards');
const empty = document.querySelector('#lab9-empty');
const errorBox = document.querySelector('#lab9-error');
const statusBox = document.querySelector('#lab9-status');
const form = document.querySelector('#lab9-form');
const detail = document.querySelector('#lab9-detail');
const sort = document.querySelector('#lab9-sort');
let editingId = null;
let saving = false;
let garlands = [];

function feedback(message = '', error = false) {
    errorBox.textContent = error ? message : '';
    errorBox.hidden = !error || !message;
    statusBox.textContent = error ? '' : message;
    statusBox.hidden = error || !message;
}

async function requestJson(url, method = 'GET', body) {
    const options = { method };
    if (body !== undefined) {
        options.headers = { 'Content-Type': 'application/json' };
        options.body = JSON.stringify(body);
    }

    let response;
    try {
        response = await fetch(url, options);
    } catch (error) {
        throw new Error('Не удалось связаться с сервером.');
    }

    if (response.status === 204) {
        return null;
    }
    const data = await response.json().catch(() => null);
    if (!response.ok || data === null) {
        throw new Error(data?.error || 'Сервер не смог обработать запрос.');
    }
    return data;
}

function visibility(garland) {
    return garland.is_public ? 'Опубликована' : 'Черновик';
}

function textElement(tag, value, className = '') {
    const element = document.createElement(tag);
    element.textContent = value;
    element.className = className;
    return element;
}

function action(label, handler, className = 'lab9-secondary') {
    const button = textElement('button', label, className);
    button.type = 'button';
    button.addEventListener('click', handler);
    return button;
}

function card(garland) {
    const element = document.createElement('article');
    element.className = 'lab9-card';

    const header = document.createElement('div');
    header.className = 'lab9-card-header';
    header.append(
        textElement('span', garland.lantern_count, 'lab9-count'),
        textElement('span', visibility(garland), 'lab9-visibility')
    );

    const actions = document.createElement('div');
    actions.className = 'lab9-actions';
    actions.append(action('Открыть', () => openDetail(garland.id)));
    if (garland.is_owner && form) {
        actions.append(
            action('Изменить', () => edit(garland)),
            action('Удалить', () => remove(garland), 'lab9-danger')
        );
    }

    element.append(header, textElement('h3', garland.title), actions);
    return element;
}

function renderCards() {
    const ordered = sort.value === 'count'
        ? [...garlands].sort((a, b) => a.lantern_count - b.lantern_count)
        : garlands;
    cards.replaceChildren(...ordered.map(card));
    empty.textContent = 'Гирлянд пока нет.';
    empty.hidden = ordered.length > 0;
}

async function refresh() {
    ({ garlands } = await requestJson(api));
    renderCards();
}

sort.addEventListener('change', renderCards);

async function openDetail(id) {
    feedback();
    try {
        const garland = await requestJson(`${api}/${id}`);
        document.querySelector('#lab9-detail-title').textContent = garland.title;
        document.querySelector('#lab9-detail-count').textContent =
            `Количество фонариков — ${garland.lantern_count} из 24`;
        document.querySelector('#lab9-detail-visibility').textContent = visibility(garland);
        if (!detail.open) {
            detail.showModal();
        }
    } catch (error) {
        feedback(error.message, true);
    }
}

function setEditor(garland = null) {
    editingId = garland?.id ?? null;
    form.reset();
    if (garland) {
        form.elements.title.value = garland.title;
        form.elements.lantern_count.value = garland.lantern_count;
        form.elements.is_public.checked = garland.is_public;
    }
    document.querySelector('#lab9-form-title').textContent =
        garland ? 'Изменение гирлянды' : 'Новая гирлянда';
    document.querySelector('#lab9-submit').textContent = garland ? 'Сохранить' : 'Добавить';
    document.querySelector('#lab9-cancel').hidden = !garland;
}

function edit(garland) {
    if (!saving) {
        feedback();
        setEditor(garland);
        form.elements.title.focus();
    }
}

async function mutate(callback, message) {
    if (saving) {
        return;
    }
    saving = true;
    form.querySelector('fieldset').disabled = true;
    feedback();
    try {
        await callback();
        try {
            await refresh();
            feedback(message);
        } catch (error) {
            feedback(`${message} Обновление галереи не удалось. Обновите страницу.`, true);
        }
    } catch (error) {
        feedback(error.message, true);
    } finally {
        saving = false;
        form.querySelector('fieldset').disabled = false;
    }
}

function remove(garland) {
    if (saving || !window.confirm(`Удалить гирлянду «${garland.title}»?`)) {
        return;
    }
    mutate(async () => {
        await requestJson(`${api}/${garland.id}`, 'DELETE');
        if (editingId === garland.id) {
            setEditor();
        }
    }, 'Гирлянда удалена.');
}

if (form) {
    form.addEventListener('submit', (event) => {
        event.preventDefault();
        const body = {
            title: form.elements.title.value,
            lantern_count: form.elements.lantern_count.valueAsNumber,
            is_public: form.elements.is_public.checked,
        };
        const id = editingId;
        mutate(async () => {
            await requestJson(id === null ? api : `${api}/${id}`, id === null ? 'POST' : 'PUT', body);
            setEditor();
        }, id === null ? 'Гирлянда добавлена.' : 'Изменения сохранены.');
    });
    document.querySelector('#lab9-cancel').addEventListener('click', () => {
        setEditor();
        feedback();
    });
}

refresh().catch((error) => {
    empty.hidden = true;
    feedback(error.message, true);
});
