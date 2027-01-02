const tg = window.Telegram?.WebApp;


export function initTelegramApp() {
    if (!tg) return;
    tg.ready();
    tg.expand();
}


export async function apiGet(path) {
    const initData = tg?.initData || "";
    const res = await fetch(path, {
        headers: {"X-Telegram-Init-Data": initData}
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
        throw new Error(data.detail || `HTTP ${res.status}`);
    }
    return data;
}
