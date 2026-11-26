let page;
let requestId = 0;

async function rpc(method, params) {
    const json = {jsonrpc: '2.0', method: method, id: ++requestId};
    if (params !== undefined) json.params = params;
    const response = await fetch(page.dataset.api, {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(json)
    });
    if (!response.ok) throw new Error('Ошибка HTTP: ' + response.status);
    return await response.json();
}

function showError(error) {
    switch (error.code) {
        case 1: alert('Вы не авторизованы, пожалуйста, авторизуйтесь'); break;
        case 2: alert('Офис уже арендуется'); break;
        case 3: alert('Офис не арендован'); break;
        case 4: alert('Нельзя снять чужую аренду'); break;
        case -32601: alert('Неизвестный метод'); break;
        case -32602: alert('Некорректный номер кабинета'); break;
        default: alert(error.message);
    }
}

async function getOfficeList() {
    const data = await rpc('info');
    if (data.error) { showError(data.error); return; }
    const ul = document.getElementById('office-list');
    ul.replaceChildren();
    let total = 0;
    for (const office of data.result) {
        const li = document.createElement('li');
        const title = document.createElement('span');
        title.textContent = `Кабинет №${office.number}: ${office.tenant || 'свободен'} — ${office.price} руб.`;
        li.className = office.tenant ? 'occupied' : 'available';
        li.appendChild(title);
        const actions = document.createElement('div');
        const book = document.createElement('button');
        book.textContent = 'Забронировать';
        book.onclick = () => booking(office.number);
        const cancel = document.createElement('button');
        cancel.textContent = 'Освободить';
        cancel.onclick = () => cancellation(office.number);
        actions.append(book, cancel);
        li.appendChild(actions);
        ul.appendChild(li);
        if (page.dataset.login && office.tenant === page.dataset.login) {
            total += office.price;
        }
    }
    document.getElementById('total').textContent = total;
}


async function changeOffice(method, number) {
    try {
        const data = await rpc(method, number);
        if (data.error) showError(data.error);
        else await getOfficeList();
    } catch (error) { alert(error.message); }
}

function booking(number) { return changeOffice('booking', number); }
function cancellation(number) { return changeOffice('cancellation', number); }

document.addEventListener('DOMContentLoaded', () => {
    page = document.getElementById('office-page');
    getOfficeList().catch(error => alert(error.message));
});
