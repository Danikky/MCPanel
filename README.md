# MCServerCore

Self-hosted веб-панель для управления Minecraft-сервером: живая консоль,
старт/стоп/kill, `server.properties`, игроки (онлайн/вайтлист/баны/опы),
файловый менеджер и бекапы — всё из браузера, без прямого SSH на сервер.

<p align="center">
  <img src="docs/screenshots/console.png" width="49%" alt="Консоль">
  <img src="docs/screenshots/login.png" width="49%" alt="Вход">
</p>

## Возможности

- **Живая консоль** сервера через WebSocket (вывод стримится построчно, ввод команд из браузера)
- **Старт / стоп / kill** управляемого Java-процесса
- **Игроки** — кто онлайн прямо сейчас, вайтлист, баны, операторы; op/deop/kick/ban/pardon одной кнопкой
- **`server.properties`** — редактирование настроек сервера из UI
- **Файловый менеджер** — просмотр/создание/переименование/удаление внутри папки сервера
- **Бекапы** — создание, переименование, удаление снапшотов
- **Роли**: `admin` (полный доступ) и `viewer` (только просмотр — без команд, без файлов/бекапов)
- Мониторинг CPU/RAM/диска в реальном времени

## Интерфейс

<table>
  <tr>
    <td align="center" width="50%">
      <img src="docs/screenshots/servers.png" width="100%" alt="Список серверов">
      <br><b>Список серверов</b> — создание, запуск, остановка, мониторинг
    </td>
    <td align="center" width="50%">
      <img src="docs/screenshots/settings.png" width="100%" alt="Настройки server.properties">
      <br><b>Настройки</b> — удобный редактор <code>server.properties</code>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="docs/screenshots/files.png" width="100%" alt="Файловый менеджер">
      <br><b>Файлы</b> — загрузка, редактирование, архивы в браузере
    </td>
    <td align="center" width="50%">
      <img src="docs/screenshots/backups.png" width="100%" alt="Бекапы">
      <br><b>Бекапы</b> — резервные копии в один клик
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="docs/screenshots/scheduler.png" width="100%" alt="Планировщик задач">
      <br><b>Планировщик</b> — автозапуск, рестарт и команды по расписанию
    </td>
    <td align="center" width="50%">
      <img src="docs/screenshots/core.png" width="100%" alt="Ядро сервера">
      <br><b>Ядро</b> — Paper / Fabric / Forge / Vanilla, аргументы JVM
    </td>
  </tr>
  <tr>
    <td align="center" colspan="2">
      <img src="docs/screenshots/status.png" width="55%" alt="Публичный статус">
      <br><b>Публичный статус</b> — отдельная страница для игроков, без авторизации
    </td>
  </tr>
</table>

## Быстрый старт

### Вариант 1: Вручную (Python + venv)

```bash
git clone https://github.com/Danikky/MCPanel.git
cd MCPanel
./setup.sh     # venv + зависимости + папка server/
./launch.sh    # запуск на http://localhost:5245
```

### Вариант 2: Docker (рекомендуется для продакшена)

```bash
git clone https://github.com/Danikky/MCPanel.git
cd MCPanel
docker compose up -d
```

Панель будет доступна на `http://localhost:5245`. Данные (БД, серверы)
хранятся в папках `./data` и `./servers` рядом с `docker-compose.yml`.

**Первый запуск:** панель создаст администратора и выведет случайный пароль
в логи — посмотри его через `docker compose logs mcservercore`.

**Обновление:**
```bash
docker compose down
git pull
docker compose build
docker compose up -d
```

**Переменные окружения** задаются в `docker-compose.yml` или через `.env`:
- `SECRET_KEY` — секрет для сессий (сгенерируй: `python3 -c "import secrets; print(secrets.token_hex(32))"`)
- `ADMIN_USERNAME` / `ADMIN_PASSWORD` — учётка админа (или оставь пустым для автогенерации)
- `MCSC_PUBLIC_URL` — публичный адрес панели (для ссылок в установщике)

Полный список переменных — в [.env.example](.env.example).

---

При первом запуске панель сама создаёт администратора и печатает
случайный пароль в консоль — сохрани его, второй раз он не покажется.
Положи `.jar`-ядро сервера (или `.sh`/`.bat`-скрипт запуска) в `server/` —
панель подхватит его автоматически при нажатии «Старт».

Все настройки — через переменные окружения (или файл `.env`), полный
список и дефолты — в [.env.example](.env.example).

## Деплой в прод

**Docker** (рекомендуется): `docker compose up -d` — панель, БД и Java в одном
контейнере, данные в томах. Нюансы nginx/HTTPS — ниже.

**Вручную (systemd + nginx):** отдельный домен + HTTPS + systemd + nginx как
reverse proxy для WebSocket — пошагово в [DEPLOY.md](DEPLOY.md).

## Стек

Flask + Flask-SocketIO (живая консоль) + Flask-Login + SQLAlchemy,
Jinja2-шаблоны без сборки фронтенда, тёмная стеклянная тема на чистом CSS.
Архитектура пакета описана в [CLAUDE.md](CLAUDE.md#architecture).

## Статус проекта

Проект активно допиливается — открытый список того, что уже сделано,
что чинится и что планируется, ведётся в [REVIEW.md](REVIEW.md).

## Лицензия

[PolyForm Noncommercial 1.0.0](LICENSE) — используй, форкай, меняй,
распространяй свободно для любых **некоммерческих** целей. Зарабатывать
на этом коде (продавать хостинг на его основе, брать деньги за доступ и
т.п.) может только правообладатель. Подробности — в файле [LICENSE](LICENSE).
