import re
import secrets
import string

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from flask import request

from kintai_tracker import app, db
from kintai_tracker.models.models import PermittedAdress


class Password:
    """パスワード関連の処理をまとめたユーティリティクラス"""

    _ph = PasswordHasher()

    # ポリシー設定
    _PATTERN = re.compile(
        r"^[0-9A-Za-z]{6,20}$"
    )  # 文字数＝6～20字　使用可能文字=英数字
    _ONLY_NUM = re.compile(r"^[0-9]+$")
    _ONLY_ALPHA = re.compile(r"^[A-Za-z]+$")
    _TEMP_LENGTH = 8  # 仮パスワードの文字数
    _EXCLUDED = "[oO0iIlL1]"  # 仮パスワードから除く文字（見分けが難しいため）

    @classmethod
    def hash(cls, plain: str) -> str:
        """平文パスワードをArgon2でハッシュ化"""
        return cls._ph.hash(plain)

    @classmethod
    def verify(cls, hashed: str, plain: str) -> bool:
        """入力パスワードがハッシュと一致するか検証"""
        try:
            return cls._ph.verify(hashed, plain)
        except VerifyMismatchError:
            return False

    @classmethod
    def meets_policy(cls, text: str) -> bool:
        """パスワードがポリシーを満たすか判定"""
        if not cls._PATTERN.fullmatch(text):
            return False
        if cls._ONLY_NUM.fullmatch(text):
            return False
        if cls._ONLY_ALPHA.fullmatch(text):
            return False
        return True

    @classmethod
    def generate_temp(cls) -> str:
        """ポリシーを満たす仮パスワードを生成"""
        allowed = re.sub(cls._EXCLUDED, "", string.ascii_letters + string.digits)
        pw = ""
        while not cls.meets_policy(pw):
            pw = "".join(secrets.choice(allowed) for _ in range(cls._TEMP_LENGTH))
        return pw


def is_ip_permitted() -> bool:
    """
    クライアントIPアドレスが許可されているIPアドレスかどうか検証
    """

    ip_restriction = app.config.get("IP_RESTRICTION")

    # アクセス制限を行わない設定であればTrueを返す
    if not ip_restriction:
        return True

    # 許可されているIPアドレスを取得
    permitted_ip_list = db.session.execute(db.select(PermittedAdress)).scalars().all()

    # クライアントIPアドレスを取得
    client_ip = request.remote_addr

    return True if client_ip in permitted_ip_list else False
