"""
create_app() — фабрика приложения (вместо Flask(__name__) на уровне модуля,
как было раньше). Даёт нормальный путь для тестов: каждый тест может
поднять свежий app с чистой in-memory БД через create_app(TestConfig).
"""
import logging
import os

try:
    from dotenv import load_dotenv
    load_dotenv()  # до импорта app.config, который читает os.environ при загрузке класса
except ImportError:
    pass  # python-dotenv не обязателен — переменные окружения можно задать и без него

from flask import Flask, g, render_template
from flask_login import current_user
from flask_socketio import join_room

from app.config import Config
from app.extensions import csrf, db, login_manager, socketio
from app.fs_utils import return_main_dir
from app.models import User, cleanup_console_output, ensure_first_admin, ensure_schema_migrations
from app.routes import register_blueprints
from app.scheduler import TaskScheduler
from app.server_registry import ServerRegistry

logger = logging.getLogger(__name__)


def _setup_logging(debug: bool) -> None:
    """Настраивает логирование один раз: stdout + уровень из DEBUG.
    Сторонние библиотеки (werkzeug/engineio) приглушены до WARNING, чтобы
    не заспамить лог на каждый HTTP-запрос/heartbeat."""
    root = logging.getLogger()
    if root.handlers:
        return  # уже настроено (повторный create_app в тестах)
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s", datefmt="%Y-%m-%d %H:%M:%S",
    ))
    root.addHandler(handler)
    root.setLevel(logging.DEBUG if debug else logging.INFO)
    for noisy in ("werkzeug", "engineio.server", "socketio.server", "apscheduler.executors"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


def create_app(config_class=Config):
    root = return_main_dir()
    app = Flask(
        __name__,
        template_folder=os.path.join(root, "templates"),
        static_folder=os.path.join(root, "static"),
    )
    app.config.from_object(config_class)
    _setup_logging(app.config["DEBUG"])

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    csrf.init_app(app)
    socketio.init_app(app, cors_allowed_origins=app.config["CORS_ORIGINS"])

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    register_blueprints(app)

    # Глобальные обработчики ошибок — раньше не было вовсе: любой необработанный
    # exception давал голый HTML Werkzeug, а 404/403 не рендерились штатно.
    @app.errorhandler(404)
    def not_found(e):
        return render_template("error.html", error="Страница не найдена"), 404

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("error.html", error="Доступ запрещён"), 403

    @app.errorhandler(500)
    def internal_error(e):
        logger.exception("Внутренняя ошибка сервера (500)")
        return render_template("error.html", error="Внутренняя ошибка сервера"), 500

    @app.errorhandler(413)
    def too_large(e):
        return render_template("error.html", error="Файл слишком большой для загрузки"), 413

    # Реестр управляемых Minecraft-серверов — один ServerManager на каждую
    # строку Server в БД, создаются лениво (см. app/server_registry.py).
    # Несколько серверов под одной панелью — см. app/routes/servers.py.
    app.server_registry = ServerRegistry(app)

    with app.app_context():
        db.create_all()
        ensure_schema_migrations()
        ensure_first_admin(app.config["ADMIN_USERNAME"], app.config["ADMIN_PASSWORD"])
        # Ротация console_output при старте — таблица больше не растёт бесконечно.
        cleanup_console_output(app.config["CONSOLE_RETENTION_DAYS"])

    # Планировщик задач (авто-бекапы/рестарты/команды) — app/scheduler.py.
    # Стартует после db.create_all()/server_registry, потому что джобы сразу
    # читают ScheduledTask из БД и дёргают ServerManager через реестр.
    app.task_scheduler = TaskScheduler(app)
    app.task_scheduler.start()

    @app.context_processor
    def inject_current_server():
        # g.server выставляется декоратором with_server (app/decorators.py) —
        # доступен в base.html для server-scoped навигации без того, чтобы
        # каждый роут явно прокидывал его в render_template.
        return {"current_server": getattr(g, "server", None)}

    @socketio.on('connect', namespace='/server')
    def handle_connect():
        logger.debug("Клиент подключился к WebSocket")

    @socketio.on('join', namespace='/server')
    def handle_join(data):
        # Живая консоль скоуплена по комнатам server-<id>, чтобы клиент видел
        # вывод только своего сервера, а не всех сразу (см. ServerManager.
        # get_console_output). Пускаем в комнату только залогиненных —
        # WebSocket-соединение несёт ту же Flask-сессию, что и обычные запросы.
        if not current_user.is_authenticated:
            return False
        server_id = data.get('server_id') if isinstance(data, dict) else None
        if server_id is None:
            return False
        join_room(f"server-{server_id}")

    return app
