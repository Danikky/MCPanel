"""
Вся конфигурация приложения — в одном месте, читается из окружения (.env
подхватывается автоматически, если установлен python-dotenv). Раньше эти
настройки были раскиданы константами по main.py.
"""
import os
import secrets

from app.fs_utils import return_main_dir


def _env_or(name: str, default: str) -> str:
    """Переменная окружения, но пустая строка считается «не задана».

    Нужно потому, что .env.example содержит эти ключи пустыми — если
    пользователь скопирует его в .env как есть, os.environ.get вернёт ""
    (переменная существует!), а не дефолт, и путь к БД/ключу сломается.
    """
    value = os.environ.get(name)
    return value if value else default


def _load_or_create_secret_key() -> str:
    """
    SECRET_KEY: из окружения, если задан; иначе генерируется один раз и
    сохраняется в .flask_secret_key (в .gitignore) — чтобы не хардкодить
    секрет в исходниках и не терять сессии при каждом рестарте.

    Путь к файлу ключа настраивается через MCSC_SECRET_KEY_FILE — в Docker
    его стоит указать на том (напр. /app/data/.flask_secret_key), иначе
    авто-сгенерированный ключ лежит в эфемерной ФС контейнера и сессии
    слетают при пересоздании.
    """
    env_key = os.environ.get("SECRET_KEY")
    if env_key:
        return env_key
    key_file = _env_or(
        "MCSC_SECRET_KEY_FILE",
        os.path.join(return_main_dir(), ".flask_secret_key"),
    )
    if os.path.exists(key_file):
        with open(key_file, "r") as f:
            return f.read().strip()
    key = secrets.token_hex(32)
    # Файл с правами только для владельца — чтобы другие юзеры системы не прочли
    fd = os.open(key_file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(key)
    return key


class Config:
    SECRET_KEY = _load_or_create_secret_key()
    # Путь к БД: из MCSC_DATABASE_PATH (для Docker/вынесенного data/), иначе
    # DataBase.db рядом с проектом (дефолт для локального запуска). Пустая
    # строка в .env считается «не задана» (см. _env_or).
    SQLALCHEMY_DATABASE_URI = "sqlite:///" + _env_or(
        "MCSC_DATABASE_PATH", os.path.join(return_main_dir(), "DataBase.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    DEBUG = os.environ.get("MCSC_DEBUG", "0") == "1"
    HOST = os.environ.get("MCSC_HOST", "0.0.0.0")
    PORT = int(os.environ.get("MCSC_PORT", "5245"))

    # Публичная регистрация выключена по умолчанию — без неё все аккаунты
    # заводятся вручную (см. app.models.ensure_first_admin), что не даёт
    # анонимам самим себя зарегистрировать с полным доступом.
    ALLOW_REGISTRATION = os.environ.get("ALLOW_REGISTRATION", "0") == "1"

    ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD")  # None -> сгенерировать случайный

    # Сколько строк консоли хранить до ротации (дней). 0 — не чистить.
    CONSOLE_RETENTION_DAYS = int(os.environ.get("MCSC_CONSOLE_RETENTION_DAYS", "30"))

    # По умолчанию — same-origin (панель сама отдаёт свой UI, кросс-доменные
    # запросы не нужны). Для dev/отдельного фронта задай MCSC_CORS_ORIGINS.
    CORS_ORIGINS = os.environ.get("MCSC_CORS_ORIGINS", "")

    # Дефолты для памяти JVM у новых серверов (каждый Server хранит свои
    # java_xmx/java_xms в БД — эти значения используются только при создании).
    JAVA_XMX = os.environ.get("MCSC_JAVA_XMX", "2G")
    JAVA_XMS = os.environ.get("MCSC_JAVA_XMS", "1G")

    # Лимит на загрузку файлов (в первую очередь — ядро сервера через
    # /servers/<id>/core/upload). Werkzeug сам отдаёт 413, если превышено.
    # Дефолт 4096 МБ — синхронизирован с .env.example и DEPLOY.md (nginx
    # client_max_body_size должен быть не меньше этого значения).
    MAX_CONTENT_LENGTH = int(os.environ.get("MCSC_MAX_UPLOAD_MB", "4096")) * 1024 * 1024

    # Внешний адрес панели (https://panel.example.com) — его зашивает в
    # .bat-установщик сборки. Не задан — берётся адрес, с которого открыли
    # панель (см. app/routes/clientpack.public_base).
    PUBLIC_URL = os.environ.get("MCSC_PUBLIC_URL", "").strip() or None
