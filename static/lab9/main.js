const lab9 = document.querySelector('.lab9');
const api = lab9.dataset.api;
const days = document.querySelectorAll('.lab9-day');
const filter = document.querySelector('#lab9-filter');
const form = document.querySelector('#lab9-form');
const detail = document.querySelector('#lab9-detail');
const errorBox = document.querySelector('#lab9-error');
const messageBox = document.querySelector('#lab9-message');
let editing = null;
let saving = false;

function feedback(message = '', error = false) {
    errorBox.textContent = error ? message : '';
    errorBox.hidden = !error || !message;
    messageBox.textContent = error ? '' : message;
    messageBox.hidden = error || !message;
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
    } catch {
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

function textElement(tag, text, className = '') {
    const element = document.createElement(tag);
    element.textContent = text;
    element.className = className;
    return element;
}

function button(label, handler, className = 'lab9-secondary') {
    const element = textElement('button', label, className);
    element.type = 'button';
    element.addEventListener('click', handler);
    return element;
}

function createCard(stop) {
    const card = document.createElement('article');
    card.className = 'lab9-stop';

    const actions = document.createElement('div');
    actions.className = 'lab9-actions';
    actions.append(button('Подробнее', () => openDetail(stop.id)));
    if (stop.is_owner && form) {
        actions.append(
            button('Изменить', () => editStop(stop)),
            button('Удалить', () => removeStop(stop), 'lab9-danger')
        );
    }

    card.append(textElement('h4', stop.title), textElement('p', stop.address));
    if (stop.is_owner) {
        card.append(textElement('p', stop.is_public ? 'Опубликовано' : 'Черновик', 'lab9-visibility'));
    }
    card.append(actions);
    return card;
}

async function refresh() {
    const { stops } = await requestJson(api);
    for (const day of days) {
        const points = stops.filter(stop => stop.evening === Number(day.dataset.evening));
        day.querySelector('.lab9-stops').replaceChildren(...points.map(createCard));
        const empty = day.querySelector('.lab9-empty');
        empty.textContent = 'Пока нет точек.';
        empty.hidden = points.length > 0;
    }
}

filter.addEventListener('change', () => {
    const selected = filter.value;
    for (const day of days) {
        day.hidden = selected !== '' && day.dataset.evening !== selected;
    }
});

async function openDetail(id) {
    feedback();
    try {
        const stop = await requestJson(`${api}/${id}`);
        document.querySelector('#lab9-detail-title').textContent = stop.title;
        document.querySelector('#lab9-detail-evening').textContent = `Вечер ${stop.evening}`;
        document.querySelector('#lab9-detail-address').textContent = stop.address;
        document.querySelector('#lab9-detail-visibility').textContent =
            stop.is_public ? 'Опубликовано' : 'Черновик';
        if (!detail.open) {
            detail.showModal();
        }
    } catch (error) {
        feedback(error.message, true);
    }
}

function setEditor(stop = null) {
    editing = stop?.id ?? null;
    form.reset();
    if (stop) {
        form.elements.title.value = stop.title;
        form.elements.address.value = stop.address;
        form.elements.evening.value = stop.evening;
        form.elements.is_public.checked = stop.is_public;
    }
    document.querySelector('#lab9-form-title').textContent = stop ? 'Изменить точку' : 'Добавить ёлку';
    document.querySelector('#lab9-submit').textContent = stop ? 'Сохранить' : 'Добавить';
    document.querySelector('#lab9-cancel').hidden = !stop;
}

function editStop(stop) {
    if (!saving) {
        feedback();
        setEditor(stop);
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
        } catch {
            feedback(`${message} Обновление календаря не удалось. Обновите страницу.`, true);
        }
    } catch (error) {
        feedback(error.message, true);
    } finally {
        saving = false;
        form.querySelector('fieldset').disabled = false;
    }
}

function removeStop(stop) {
    if (saving || !window.confirm(`Удалить точку «${stop.title}»?`)) {
        return;
    }
    mutate(async () => {
        await requestJson(`${api}/${stop.id}`, 'DELETE');
        if (editing === stop.id) {
            setEditor();
        }
    }, 'Точка удалена.');
}

if (form) {
    form.addEventListener('submit', (event) => {
        event.preventDefault();
        const body = {
            title: form.elements.title.value,
            address: form.elements.address.value,
            evening: Number(form.elements.evening.value),
            is_public: form.elements.is_public.checked,
        };
        const id = editing;
        mutate(async () => {
            await requestJson(id === null ? api : `${api}/${id}`, id === null ? 'POST' : 'PUT', body);
            setEditor();
        }, id === null ? 'Точка добавлена.' : 'Изменения сохранены.');
    });
    document.querySelector('#lab9-cancel').addEventListener('click', () => {
        setEditor();
        feedback();
    });
}

refresh().catch((error) => {
    for (const day of days) {
        day.querySelector('.lab9-empty').hidden = true;
    }
    feedback(error.message, true);
});
