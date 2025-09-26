from datetime import date

from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from kintai_tracker import app, db
from kintai_tracker.models.models import Attendance, CorrectionRequest, User
from kintai_tracker.utils.mail import ChangePasswordMail
from kintai_tracker.utils.security import Password


@app.route("/mypage")
@login_required
def mypage():
    """
    マイページ
    - 要ログイン
    - 出退勤ボタンを表示
    - 指定月（または今月）の出勤実績を表示
    - 管理者向け：未承認の打刻修正申請があれば通知
    """

    # 指定月（または今月）の出勤実績を抽出
    year = request.args.get(key="year", default=this_year(), type=int)
    month = request.args.get(key="month", default=this_month(), type=int)

    start_date = date(year, month, 1)
    end_date = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)

    attendance_records = (
        db.session.execute(
            db.select(Attendance)
            .where(Attendance.user_id == current_user.id)
            .where(Attendance.work_date >= start_date)
            .where(Attendance.work_date < end_date)
            .order_by(Attendance.work_date.desc())
        )
        .scalars()
        .all()
    )

    # 管理者向け：未承認の打刻修正申請があれば通知
    if current_user.is_admin:
        pending_connection_requests = (
            db.session.execute(
                db.select(CorrectionRequest).where(
                    CorrectionRequest.status == "pending"
                )
            )
            .scalars()
            .all()
        )

        if len(pending_connection_requests) > 0:
            admin_link = url_for("correctionrequest.index_view")
            flash(
                f"{len(pending_connection_requests)}件の承認待ち申請があります。"
                f'<a href="{admin_link}" class="alert-link">確認する</a>',
                category="warning",
            )

    today = date.today()

    return render_template(
        "mypage.html",
        # user=current_user,
        year=year,
        month=month,
        current_year=today.year,
        current_month=today.month,
        attendance_records=attendance_records,
    )


@app.route("/changepw", methods=["GET", "POST"])
@login_required
def change_pw():
    """
    パスワード変更
    - 要ログイン
    """
    if request.method == "GET":
        flash(
            "アルファベットと数字を使って、6～20文字で設定してください。",
            category="info",
        )
        return show_changepw_form()
    else:
        new_pw_1, new_pw_2 = (
            request.form.get("new_password_1"),
            request.form.get("new_password_2"),
        )
        return process_changepw(new_pw_1, new_pw_2)


def show_changepw_form():
    """パスワード変更フォームを表示"""
    return render_template("form_change_pw.html", user=current_user)


def process_changepw(new_pw_1, new_pw_2):
    """パスワード変更処理"""
    if new_pw_1 != new_pw_2:
        # パスワードが一致しているか

        flash("2つのパスワードが一致しません。", category="warning")
        return show_changepw_form()

    new_password = new_pw_1

    if not Password.meets_policy(new_password):
        # パスワードがポリシーにマッチしているか

        flash(
            "アルファベットと数字を使って、6～20文字で設定してください。",
            category="warning",
        )
        return show_changepw_form()

    # パスワード変更通知メールを送る
    mail = ChangePasswordMail(current_user.email)
    res = mail.send()

    if res:
        # メール送信成功 -> DBのパスワードを変更する
        user = db.get_or_404(User, current_user.id)
        user.password = Password.hash(new_password)
        db.session.commit()

        flash("パスワードを変更しました。", category="success")
        return redirect(url_for("mypage"))
    else:
        # メール送信失敗
        flash(
            "システムエラーにより、パスワードを変更できませんでした。",
            category="danger",
        )
        show_changepw_form()


def this_year() -> int:
    return date.today().year


def this_month() -> int:
    return date.today().month
