import logging
import os
from logging.handlers import SMTPHandler

from flask import Flask
from flask_admin import Admin
from flask_admin.contrib.sqla import ModelView
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase


# ---------------------------------------------------------
# Baseクラス定義（SQLAlchemy 2.0スタイル）
# ---------------------------------------------------------
class Base(DeclarativeBase):
    pass


# ---------------------------------------------------------
# Flaskアプリ初期化
# ---------------------------------------------------------
app = Flask(__name__)
config = {
    "default": "kintai_tracker.config.DevelopmentConfig",
    "development": "kintai_tracker.config.DevelopmentConfig",
    "production": "kintai_tracker.config.ProductionConfig",
}
config_name = os.getenv("CONFIG", "default")
app.config.from_object(config[config_name])

# ---------------------------------------------------------
# 拡張機能初期化
# ---------------------------------------------------------
db = SQLAlchemy(app, model_class=Base)
login_manager = LoginManager(app)

# ---------------------------------------------------------
# モデル・ビューのインポート
# ---------------------------------------------------------
from kintai_tracker.admin.admin import (
    AttendanceAdmin,
    CorrectionRequestAdmin,
    PermittedAdressAdmin,
    UserAdmin,
)
from kintai_tracker.models.models import (
    Attendance,
    CorrectionRequest,
    PermittedAdress,
    User,
)

# ---------------------------------------------------------
# Flask-Admin初期化
# ---------------------------------------------------------
admin = Admin(app, name="管理画面", template_mode="bootstrap4")
admin.add_view(UserAdmin(User, db.session, name="ユーザー"))
admin.add_view(AttendanceAdmin(Attendance, db.session, name="出勤実績"))
admin.add_view(
    CorrectionRequestAdmin(CorrectionRequest, db.session, name="打刻修正申請")
)
admin.add_view(PermittedAdressAdmin(PermittedAdress, db.session, name="許可IPアドレス"))


# ---------------------------------------------------------
# ログ設定（SMTP）
# ---------------------------------------------------------
mail_handler = SMTPHandler(
    mailhost=(app.config.get("SMTP_ENDPOINT"), app.config.get("SMTP_PORT")),
    fromaddr=app.config.get("ERROR_MAIL_FROM"),
    toaddrs=app.config.get("ERROR_MAIL_TO_LIST"),
    subject="Application Error in %s: %s %s"
    % (
        app.config.get("APP_ID"),
        app.config.get("CLIENT_NAME"),
        app.config.get("BRANCH_NAME"),
    ),
    credentials=(
        app.config.get("SMTP_USER_USERNAME"),
        app.config.get("SMTP_USER_PASSWORD"),
    ),
    secure=(),
)
mail_handler.setLevel(logging.ERROR)
mail_handler.setFormatter(
    logging.Formatter("[%(asctime)s] %(levelname)s in %(module)s:\n%(message)s")
)

if app.debug:
    app.logger.addHandler(mail_handler)


# ---------------------------------------------------------
# Flask-Login設定
# ---------------------------------------------------------
@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


login_manager.login_view = "login"
login_manager.login_message = "ログインしてね。"

# ---------------------------------------------------------
# ルーティングのインポート（views）
# ---------------------------------------------------------
from kintai_tracker.views import attendance, auth, error, user
