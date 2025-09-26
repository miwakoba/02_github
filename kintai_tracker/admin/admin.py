from flask import flash
from flask_admin.actions import action
from flask_admin.contrib.sqla import ModelView
from flask_login import current_user

from kintai_tracker.models.models import Attendance, CorrectionRequest


class AdminOnlyView(ModelView):
    def is_accessible(self):
        return current_user.is_authenticated and current_user.is_admin

    def inaccessible_callback(self, name, **kwargs):
        from flask import flash, redirect, url_for

        flash("管理者のみがアクセスできます。", category="danger")
        return redirect(url_for("login"))


class UserAdmin(AdminOnlyView):
    # 一覧画面に表示するカラム
    column_list = (
        "id",
        "user_name",
        "is_at_work",
        "num_of_attendance",
        "rank",
        "is_admin",
        "is_locked",
    )

    form_columns = ["last_name", "first_name", "email", "is_admin"]

    column_labels = {
        "id": "ユーザーID",
        "email": "メールアドレス",
        "password": "パスワード",
        "last_name": "姓",
        "first_name": "名",
        "is_admin": "管理者権限",
        "status": "ステータス",
        "num_of_attendance": "今月の出勤回数",
        "is_at_work": "出勤中",
        "failed_attempts": "ログイン失敗回数",
        "is_locked": "アカウントロック",
        "locked_until": "アカウントロック期限",
        "user_name": "氏名",
        "rank": "ランク",
    }
    column_formatters = {
        "is_at_work": lambda v, c, m, p: "〇" if m.is_at_work else "×",
        "is_admin": lambda v, c, m, p: "〇" if m.is_admin else "×",
        "is_locked": lambda v, c, m, p: "🔒" if m.is_locked else "",
    }


class AttendanceAdmin(AdminOnlyView):
    column_list = (
        "work_date",
        "user_name",
        "clock_in_display",
        "clock_out_display",
        "working_hours",
        "correction_status",
    )

    column_labels = {
        "id": "id",
        "user_id": "ユーザーID",
        "work_date": "日付",
        "clock_in_time": "出勤時刻",
        "clock_out_time": "退勤時刻",
        "user_name": "ユーザー名",
        "clock_in_display": "出勤時刻",
        "clock_out_display": "退勤時刻",
        "working_hours": "労働時間",
        "correction_status": "申請ステータス",
    }

    form_columns = ["user_id", "work_date", "clock_in_time", "clock_out_time"]


class CorrectionRequestAdmin(AdminOnlyView):
    # 編集や削除は制御（必要に応じて）
    can_edit = False
    can_delete = False
    can_create = False

    column_list = (
        "status",
        "user_name",
        "work_date",
        "original_clock_in",
        "original_clock_out",
        "corrected_clock_in",
        "corrected_clock_out",
        "reason",
        "submitted_at",
        "reviewer_name",
    )

    column_labels = {
        "id": "id",
        "user_id": "ユーザーID",
        "attendance_id": "出勤実績ID",
        "original_clock_in": "修正前の出勤",
        "original_clock_out": "修正前の退勤",
        "corrected_clock_in": "修正後の出勤",
        "corrected_clock_out": "修正後の退勤",
        "reason": "理由",
        "status": "ステータス",
        "submitted_at": "申請日",
        "reviewed_by": "承認者ID",
        "reviewed_at": "承認日",
        "user_name": "申請者",
        "reviewer_name": "承認者",
        "work_date": "日付",
    }

    @action("approve", "承認", "選択した申請を承認しますか？")
    def action_approve(self, ids):
        """選択した修正申請を承認にする"""
        try:
            for req_id in ids:
                req = self.session.get(CorrectionRequest, req_id)
                if req:
                    # 出勤実績を書き換える
                    attendance = self.session.get(Attendance, req.attendance_id)
                    attendance.clock_in_time = req.corrected_clock_in
                    attendance.clock_out_time = req.corrected_clock_out

                    # 承認済にする
                    req.status = "approved"
                    req.reviewed_by = current_user.id
            self.session.commit()
            flash(f"{len(ids)} 件の申請を承認しました。", "success")
        except Exception as e:
            self.session.rollback()
            flash(f"承認処理でエラーが発生しました: {e}", "error")

    @action("reject", "却下", "選択した申請を却下しますか？")
    def action_reject(self, ids):
        """選択した修正申請を却下にする"""
        try:
            for req_id in ids:
                req = self.session.get(CorrectionRequest, req_id)
                if req:
                    req.status = "rejected"
            self.session.commit()
            flash(f"{len(ids)} 件の申請を却下しました。", "info")
        except Exception as e:
            self.session.rollback()
            flash(f"却下処理でエラーが発生しました: {e}", "error")


class PermittedAdressAdmin(AdminOnlyView):
    column_list = {"key", "value"}
