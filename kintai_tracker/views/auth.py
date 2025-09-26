import time

from flask import flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_user, logout_user

from kintai_tracker import app, db
from kintai_tracker.models.models import User
from kintai_tracker.utils.mail import ReissuePasswordMail
from kintai_tracker.utils.security import Password


@app.route("/login", methods=["GET", "POST"])
def login():
    """
    ログイン処理
    - GET: ログインフォームを表示
    - POST: 入力されたIDとパスワードで認証を実行
    """
    if current_user.is_authenticated:
        return redirect(url_for("mypage"))

    if request.method == "GET":
        return show_login_form()
    else:
        user_id = request.form.get("id", type=int)
        pw = request.form.get("password")
        return process_login(user_id, pw)


def show_login_form():
    """ログインフォームを表示"""
    return render_template("form_login.html")


def process_login(user_id: int, password: str):
    """
    ログイン認証処理
    - ユーザー存在確認
    - ロック状態確認
    - パスワード認証
    - 成功時はセッション開始、失敗時はカウンタ更新
    """
    max_failed_attempts = app.config.get("MAX_FAILED_ATTEMPTS")
    locked_minutes = app.config.get("LOCKED_MINUTES")

    user = db.session.get(User, user_id)

    # ユーザー存在確認
    if user is None:
        flash("ユーザーが存在しません。", category="danger")
        return show_login_form()

    now = int(time.time())

    # ロック状態確認
    if user.is_locked:
        if now < user.locked_until:
            flash("アカウントはロック中です。", category="danger")
            return show_login_form()
        else:
            # ロック解除（時間経過）
            user.is_locked = False
            user.failed_attempts = 0
            user.locked_until = None
            db.session.commit()

    # パスワード認証
    if Password.verify(user.password, password):
        # 成功 → カウンタリセット
        user.failed_attempts = 0
        db.session.commit()
        login_user(user)
        return redirect(url_for("mypage"))
    else:
        # 失敗 → カウンタ増加
        user.failed_attempts += 1
        if user.failed_attempts >= max_failed_attempts:
            user.is_locked = True
            user.locked_until = now + locked_minutes * 60
            flash(
                f"アカウントがロックされました。{locked_minutes}分後に解除されます。",
                category="danger",
            )
        else:
            flash("パスワードが違います。", category="danger")
        db.session.commit()
        return show_login_form()


@app.route("/reissue_pw", methods=["GET", "POST"])
def reissue_pw():
    """
    パスワード再発行
    - GET: 再発行リクエストフォームを表示
    - POST: 入力された情報を確認し、仮パスワードを発行してメール送信
    """

    if request.method == "GET":
        return show_reissuepw_form()
    else:
        user_id = request.form.get("id", type=int)
        email = request.form.get("email")
        return process_reissue_pw(user_id, email)


def show_reissuepw_form():
    """パスワード再発行リクエスト用のフォームを表示"""
    return render_template("form_reissue_pw.html")


def process_reissue_pw(user_id: int, email_input: str):
    """
    パスワード再発行処理
    - ユーザー存在確認
    - メールアドレス一致確認
    - 仮パスワード生成・送信
    - 成功時はDB更新、失敗時はエラーメッセージ表示
    """
    user = db.session.get(User, user_id)

    if user is None:
        flash("ユーザーが存在しません。", category="danger")
        return show_reissuepw_form()

    if user.email != email_input:
        flash("メールアドレスが一致しません。", category="danger")
        return show_reissuepw_form()

    # 仮パスワードを発行しメール送信
    plain_password = Password.generate_temp()
    mail = ReissuePasswordMail(user.email, plain_password)
    res = mail.send()

    if res:
        # メール送信成功 → DB更新
        user.password = Password.hash(plain_password)
        db.session.commit()
        flash("仮パスワードをメールにて通知しました。", category="success")
        return redirect(url_for("login"))
    else:
        # メール送信失敗
        flash(
            "システムエラーにより、仮パスワードを発行できませんでした。",
            category="danger",
        )
        return show_reissuepw_form()


@app.route("/logout")
def logout():
    """
    ログアウト
    """
    logout_user()
    session.clear()
    return redirect(url_for("login"))
