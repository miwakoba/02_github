import csv
from datetime import date, datetime, time
from io import StringIO

from flask import Response, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from kintai_tracker import app, db
from kintai_tracker.models.models import Attendance, CorrectionRequest, User
from kintai_tracker.utils.security import is_ip_permitted
from kintai_tracker.utils.time_utils import round_down_to_minute


@app.route("/clock_in")
@login_required
def clock_in():
    """
    出勤処理
    - ログイン必須
    - IPチェックを通過した場合のみ有効
    - 出勤時刻を記録し、マイページへリダイレクト
    """
    # 1. IPチェック（社内ネットワーク以外からの不正打刻防止）
    if not is_ip_permitted():
        flash("この場所からは打刻できません。", category="danger")
        return redirect(url_for("mypage"))

    today = date.today()
    now = datetime.now().time()

    # 2. 本日の出勤記録がすでにあるか確認
    attendance_today = db.session.execute(
        db.select(Attendance).filter(
            Attendance.user_id == current_user.id, Attendance.work_date == today
        )
    ).scalar_one_or_none()

    if attendance_today:
        flash("すでに本日の出勤打刻が済んでいます。", category="warning")
        return redirect(url_for("mypage"))

    # 3. 出勤実績の登録
    attendance = Attendance(
        user_id=current_user.id,
        work_date=today,
        clock_in_time=round_down_to_minute(now),
    )
    db.session.add(attendance)

    # 4. ユーザー情報の更新
    user = db.session.get(User, current_user.id)
    user.is_at_work = True
    user.num_of_attendance += 1

    # 5. DBへ反映
    db.session.commit()

    # 6. マイページへリダイレクト
    flash("出勤打刻をしました。", category="success")
    return redirect(url_for("mypage"))


@app.route("/clock_out", methods=["GET", "POST"])
@login_required
def clock_out():
    """
    退勤処理
    - ログイン必須
    - IPチェックを通過した場合のみ有効
    - 退勤時刻を記録し、マイページへリダイレクト
    """
    # 1. IPチェック
    if not is_ip_permitted():
        flash("この場所からは打刻できません。", category="danger")
        return redirect(url_for("mypage"))

    today = date.today()
    now = datetime.now()

    # 2. 本日の出勤記録を取得
    attendance_today = db.session.execute(
        db.select(Attendance).filter(
            Attendance.user_id == current_user.id, Attendance.work_date == today
        )
    ).scalar_one_or_none()

    if attendance_today is None:
        flash("本日の出勤記録がありません。", category="danger")
        return redirect(url_for("mypage"))

    # 3. 退勤時刻の記録（分未満切り捨て）
    attendance_today.clock_out_time = round_down_to_minute(now)

    # 4. ユーザー情報の更新
    user = db.session.get(User, current_user.id)
    user.is_at_work = False

    # 5. DBへ反映
    db.session.commit()

    # 6. 退勤画面を表示
    flash("退勤打刻をしました。", category="success")
    return redirect(url_for("mypage"))


@app.route("/correction_request", methods=["GET", "POST"])
@login_required
def correction_request():
    """
    打刻修正申請
    - GET : 打刻修正申請フォームを表示（未打刻リンクから来た場合は対象の出勤実績idを取得）
    - POST: 打刻修正申請処理を実行
    """
    attendance_id = request.args.get("attendance_id", type=int)
    if request.method == "GET":
        return show_correction_request_form(attendance_id)
    else:
        # date = string2date(request.form.get("date"))
        clock_in_str = request.form.get("corrected_clock_in")
        clock_out_str = request.form.get("corrected_clock_out")
        reason = request.form.get("reason")
        corrected_clock_in = (
            datetime.strptime(clock_in_str, "%H:%M").time()
            if len(clock_in_str) == 5
            else datetime.strptime(clock_in_str, "%H:%M:%S").time()
        )
        corrected_clock_out = (
            datetime.strptime(clock_out_str, "%H:%M").time()
            if len(clock_out_str) == 5
            else datetime.strptime(clock_out_str, "%H:%M:%S").time()
        )

        return process_correction_request(
            attendance_id, corrected_clock_in, corrected_clock_out, reason
        )


def show_correction_request_form(attendance_id: int):
    """打刻修正申請フォームを表示"""

    # 対象の出勤実績を取得
    target_record = db.get_or_404(Attendance, attendance_id)

    return render_template(
        "form_correction_request.html",
        user=current_user,
        target_record=target_record,
    )


def process_correction_request(
    attendance_id: int,
    corrected_clock_in: time,
    corrected_clock_out: time,
    reason: str,
):
    """打刻修正申請処理を実行"""

    # 修正対象の出勤実績を取得
    target_record = db.get_or_404(Attendance, attendance_id)

    # 他人の実績の改ざん防止　取得した実績のユーザーとフォームのユーザーがあっているか
    if target_record.user_id != current_user.id:
        flash("指定されたデータを処理できませんでした。", category="danger")
        return redirect(url_for("mypage"))

    # 打刻修正申請を新規作成
    new_request = CorrectionRequest(
        user_id=current_user.id,
        attendance_id=attendance_id,
        original_clock_in=target_record.clock_in_time,
        original_clock_out=target_record.clock_out_time,
        corrected_clock_in=corrected_clock_in,
        corrected_clock_out=corrected_clock_out,
        reason=reason,
    )
    db.session.add(new_request)
    db.session.commit()

    # 承認者に通知（メール：未実装）

    # 表示
    flash("修正申請を送信しました", category="success")
    return redirect(url_for("mypage"))


@app.route("/mypage/download/<int:year>/<int:month>")
@login_required
def download_attendance(year, month):
    records = (
        Attendance.query.filter(
            Attendance.user_id == current_user.id,
            db.extract("year", Attendance.work_date) == year,
            db.extract("month", Attendance.work_date) == month,
        )
        .order_by(Attendance.work_date)
        .all()
    )

    print(records)

    si = StringIO()
    writer = csv.writer(si)
    writer.writerow(["日付", "出勤", "退勤", "勤務時間"])
    for r in records:
        writer.writerow(
            [
                r.work_date.strftime("%Y-%m-%d"),
                r.clock_in_display,
                r.clock_out_display,
                r.working_hours or "",
            ]
        )

    response = Response(si.getvalue(), mimetype="text/csv")
    response.headers["Content-Disposition"] = (
        f"attachment; filename=attendance_{year}_{month}.csv"
    )
    return response
