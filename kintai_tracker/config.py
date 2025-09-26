import os


class Config(object):
    """共通設定（全環境で利用される基本設定）"""

    APP_NAME = "KintaiTracker"

    # ログイン関連
    MAX_FAILED_ATTEMPTS = 10  # パスワード試行許容回数
    LOCKED_MINUTES = 30  # ロックされる時間（分）

    # ------------------------------------------------------------
    # メール関連（環境変数から読み込む）
    # ------------------------------------------------------------
    ADMIN_MAIL = os.environ.get("ADMIN_MAIL", "admin@example.com")

    # AWS SES
    AWS_SES_REGION = os.environ.get("AWS_SES_REGION", "ap-northeast-1")
    AWS_SES_ACCESS_KEY_ID = os.environ.get("SES_ACCESS_KEY_ID")
    AWS_SES_SECRET_ACCESS_KEY = os.environ.get("SES_SECRET_ACCESS_KEY")

    # ユーザー通知メール
    USER_MAIL_FROM_ADDRESS = ADMIN_MAIL
    USER_MAIL_REPLYTO_ADDRESS = ADMIN_MAIL
    USER_MAIL_FEEDBACK_ADDRESS = ADMIN_MAIL

    # 開発者向けエラーメール通知
    SMTP_USER_USERNAME = os.environ.get("SMTP_USER_USERNAME")
    SMTP_USER_PASSWORD = os.environ.get("SMTP_USER_PASSWORD")
    SMTP_PORT = int(os.environ.get("SMTP_PORT", 587))
    SMTP_ENDPOINT = os.environ.get(
        "SMTP_ENDPOINT", "email-smtp.ap-northeast-1.amazonaws.com"
    )
    ERROR_MAIL_FROM = ADMIN_MAIL
    ERROR_MAIL_TO_LIST = [ADMIN_MAIL]

    # 管理画面を横幅いっぱいに広げる
    FLASK_ADMIN_FLUID_LAYOUT = True


class DevelopmentConfig(Config):
    """開発環境用の設定"""

    ENV = "development"
    DEBUG = True

    # IPアドレス制限（開発環境ではFalse)
    IP_RESTRICTION = False

    # シークレットキー（開発用はデフォルト値を用意）
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key")

    # データベース接続（環境変数から読み込む）
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "postgresql://user:password@localhost:5432/kintai_tracker"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False


class ProductionConfig(Config):
    """本番環境用の設定"""

    ENV = "production"
    DEBUG = False

    # IPアドレス制限（開発環境ではFalse)
    IP_RESTRICTION = True

    # シークレットキー（必ず環境変数で設定する）
    SECRET_KEY = os.environ.get("SECRET_KEY")

    # データベース接続（必ず環境変数で設定する）
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # セッション有効期限（秒）
    PERMANENT_SESSION_LIFETIME = int(os.environ.get("SESSION_LIFETIME", 300))
