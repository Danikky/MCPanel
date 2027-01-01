# MCServerCore Web UI — production image
#
# Состав образа:
#   - Python 3.11  — сама панель (Flask + Socket.IO)
#   - JRE headless — рантайм для запуска Minecraft-серверов (панель гоняет
#                    `java -jar ...` как дочерний процесс, без JRE сервера
#                    не стартанут). Берём именно JRE, не JDK — легче.
#
# Запуск: см. docker-compose.yml или `docker build -t mcservercore .`
FROM python:3.11-slim

# Java + минимальное окружение. Без git/сборщиков — в рантайме они не нужны.
RUN apt-get update \
    && apt-get install -y --no-install-recommends default-jre-headless \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Зависимости отдельным слоем — пересобираются только при изменении
# requirements.txt, слой с кодом кэшируется.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Код панели. .dockerignore отсекает .env, БД, data/, servers/, docs/.
COPY . .

# Каталог под БД и каталог серверов. В compose они проброшены томами
# (./data -> /app/data, ./servers -> /app/servers); создаём заранее, чтобы
# том монтировался в уже существующую директорию.
RUN mkdir -p /app/data /app/servers

# Значения по умолчанию для контейнера. Секрет и учётку админа задавай
# через окружение (см. docker-compose.yml) — здесь только безопасный дефолт.
ENV MCSC_HOST=0.0.0.0 \
    MCSC_PORT=5245 \
    MCSC_DEBUG=0 \
    MCSC_DATABASE_PATH=/app/data/DataBase.db \
    MCSC_SECRET_KEY_FILE=/app/data/.flask_secret_key

EXPOSE 5245

# Healthcheck: `/` отдаёт 200 даже без авторизации (публичная index.html).
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5245/', timeout=4)" || exit 1

# ВАЖНО: запускаем через `python main.py` (werkzeug + simple-websocket в
# threading-режиме), а НЕ через gunicorn с eventlet/gevent. ServerManager
# читает консоль сервера блокирующим subprocess.stdout.readline() в потоке —
# под зелёным monkey-patching это подвешивает event loop. Тот же запуск, что
# и в systemd-юните (launch.sh -> python3 main.py). Снаружи панель должна
# стоять за reverse-proxy (nginx) — см. DEPLOY.md.
CMD ["python", "main.py"]