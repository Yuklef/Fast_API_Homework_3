Основные функции данного Fast api сервиса
Регистрация
POST /register
Отправьте JSON с полями:

{
  "email": "example@mail.com",
  "password": "your_password"
}

Ответ: {"message": "User created"}
<img width="1265" height="766" alt="Снимок экрана 2026-03-18 204727" src="https://github.com/user-attachments/assets/70414d7c-f6d7-4fa0-8a03-c6c1ecc031f1" />


Вход / Получение токена
POST /login
Отправьте JSON с теми же полями.
В ответе получите токен:

<img width="1277" height="931" alt="Снимок экрана 2026-03-18 205242" src="https://github.com/user-attachments/assets/350ec030-20a7-4555-ac34-dae69e5d6ab6" />

Авторизация

<img width="1589" height="604" alt="image" src="https://github.com/user-attachments/assets/b7a7049e-1655-4547-a0d8-6077f3cf09cc" />


Для всех действий с собственными ссылками (/links/search, /stats, DELETE, PUT) нужно передавать токен авторизации в заголовке:

Authorization: Bearer <ваш_токен>



Создать ссылку
POST /links/shorten
Пример JSON:

{
  "links": "https://example.com",
  "alias": "myalias",        // необязательно
  "expires_in": 60           // время жизни в минутах
}

Ответ:

{
  "short_link": "myalias" // либо сгенерированный код
}

Если alias указан и уже существует — вернется ошибка.

<img width="1264" height="955" alt="Снимок экрана 2026-03-18 205251" src="https://github.com/user-attachments/assets/19081873-f9ca-4dbf-a5b4-514841f921fb" />


Перенаправление на оригинальную ссылку

Использование короткой ссылки
GET /{short_code}
Пример: GET /myalias
Должно перенаправлять на оригинальный URL, но по сути выдает рабочую сслыку по которой можно перейти.

Каждое использование увеличивает счетчик кликов и обновляет время последнего использования.


<img width="1131" height="866" alt="Снимок экрана 2026-03-18 205740" src="https://github.com/user-attachments/assets/ef548411-bc2f-495a-8652-e18ddded2ea6" />


Поиск ссылки

GET /links/search?URL=<оригинальный_URL>
Возвращает короткую ссылку, если она создана вашим пользователем.

Получение статистики

GET /stats?short_code=<код>
Выводит:

исходный URL

дату создания

количество кликов

время последнего использования

Удаление ссылки
DELETE /{short_code}
Удаляет вашу короткую ссылку.

Обновление ссылки (новый короткий код)
PUT /{short_code}
Генерирует новый короткий код для вашей ссылки.



<img width="1112" height="792" alt="Снимок экрана 2026-03-18 205818" src="https://github.com/user-attachments/assets/8e9f9848-20ea-4197-95be-51cf82521ea4" />

<img width="1175" height="709" alt="Снимок экрана 2026-03-18 210139" src="https://github.com/user-attachments/assets/b447edf3-97c4-4637-8ee5-567eaed0dd18" />

<img width="1137" height="697" alt="Снимок экрана 2026-03-18 205938" src="https://github.com/user-attachments/assets/5921486f-7648-4d88-b924-d897c7b4bc57" />

<img width="1129" height="772" alt="Снимок экрана 2026-03-18 205852" src="https://github.com/user-attachments/assets/565464ce-25b9-4ea5-818b-ee7297e1d5e7" />
