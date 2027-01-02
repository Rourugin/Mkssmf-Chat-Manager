import {initTelegramApp, apiGet} from "./tg.js";


initTelegramApp();

const out = document.getElementById("out");

apiGet("/api/me")
    .then((data) => {
        out.textContent = JSON.stringify(data, null, 2);
    })
    .catch((err) => {
        out.textContent = "Ошибка: " + err.message;
    });
