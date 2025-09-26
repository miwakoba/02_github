from datetime import date, datetime, time

from flask_login import UserMixin
from sqlalchemy import Date, DateTime, ForeignKey, String, Time
from sqlalchemy.orm import Mapped, mapped_column

from kintai_tracker import db

# from kintai_tracker.utils.security import Password


class User(UserMixin, db.Model):
    """ユーザーモデル"""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column()
    password: Mapped[str] = mapped_column(String(255), default="password")

    last_name: Mapped[str] = mapped_column()
    first_name: Mapped[str] = mapped_column()

    is_admin: Mapped[bool] = mapped_column(default=False)
    status: Mapped[str] = mapped_column(default="active")

    num_of_attendance: Mapped[int] = mapped_column(default=0)
    is_at_work: Mapped[bool] = mapped_column(default=False)

    # パスワードロック関連
    failed_attempts: Mapped[int] = mapped_column(default=0)  # ログイン失敗回数
    is_locked: Mapped[bool] = mapped_column(default=False)  # ロック状態
    locked_until: Mapped[int] = mapped_column(
        nullable=True
    )  # ロック解除予定時刻（UNIX time）

    def get_id(self):
        return self.id

    @property
    def user_name(self) -> str:
        """氏名"""
        return self.last_name + " " + self.first_name

    @property
    def rank(self) -> str:
        """出勤回数からランクを判定"""
        if self.num_of_attendance >= 24:
            return "diamond"
        elif self.num_of_attendance >= 16:
            return "gold"
        elif self.num_of_attendance >= 8:
            return "silver"
        else:
            return "bronze"

    @property
    def rank_icon(self) -> str:
        """ランクに応じたアイコン画像のパスを返す"""
        return f"img/icon_{self.rank}.png"

    @property
    def is_active(self):
        """Flask-Loginが呼ぶときにstatusを参照"""
        return self.status == "active"

    # @property
    # def is_at_work(self) -> bool:
    #     """出勤中かどうかを判別"""
    #     today = str(date.today())
    #     record = AttendanceModel.query(
    #         self.id,
    #         (AttendanceModel.date == today)
    #         & (AttendanceModel.clock_out_time.does_not_exist()),
    #     ).first()
    #     return record is not None


class Attendance(db.Model):
    """出勤実績"""

    __tablename__ = "attendances"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)

    work_date: Mapped[date] = mapped_column(Date)
    clock_in_time: Mapped[time] = mapped_column(Time)
    clock_out_time: Mapped[time] = mapped_column(Time, nullable=True)

    @property
    def user_name(self):
        """出勤者の氏名"""
        return db.session.get(User, self.user_id).user_name

    @property
    def work_date_display_short(self) -> str:
        """MM/DD形式の文字列で日付を表示する"""
        return self.work_date.strftime("%m/%d")

    @property
    def clock_in_display(self) -> str:
        """HH:mm形式の文字列で出勤時刻を表示する"""
        return self.clock_in_time.strftime("%H:%M") if self.clock_in_time else ""

    @property
    def clock_out_display(self) -> str:
        """HH:mm形式の文字列で退勤時刻を表示する"""
        return self.clock_out_time.strftime("%H:%M") if self.clock_out_time else ""

    @property
    def working_hours(self) -> str:
        """
        出勤時刻と退勤時刻から労働時間を算出する
        """

        # 出勤時刻と退勤時刻のどちらかが欠けていれば何も返さない
        if not self.clock_in_time or not self.clock_out_time:
            return None

        t_in = datetime.combine(self.work_date, self.clock_in_time)
        t_out = datetime.combine(self.work_date, self.clock_out_time)
        delta = t_out - t_in
        hours, minutes = divmod(delta.seconds // 60, 60)
        return f"{hours:02d}:{minutes:02d}"

    @property
    def correction_status(self):
        """申請ステータス"""
        req = (
            CorrectionRequest.query.filter_by(attendance_id=self.id)
            .order_by(CorrectionRequest.submitted_at.desc())
            .first()
        )
        return req.status if req else None


class CorrectionRequest(db.Model):
    """打刻修正申請"""

    __tablename__ = "correction_requests"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)

    attendance_id: Mapped[int] = mapped_column(
        ForeignKey("attendances.id"), nullable=False
    )

    original_clock_in: Mapped[time] = mapped_column(Time, nullable=False)
    original_clock_out: Mapped[time] = mapped_column(Time, nullable=True)
    corrected_clock_in: Mapped[time] = mapped_column(Time, nullable=False)
    corrected_clock_out: Mapped[time] = mapped_column(Time, nullable=False)
    reason: Mapped[str] = mapped_column(nullable=False)
    status: Mapped[str] = mapped_column(default="pending")
    # "pending", "approved", "rejected"
    submitted_at: Mapped[Date] = mapped_column(Date, default=date.today())
    reviewed_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=True)
    reviewed_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    @property
    def user_name(self):
        """申請者の氏名"""
        return db.session.get(User, self.user_id).user_name

    @property
    def reviewer_name(self):
        """承認者の氏名"""
        return db.session.get(User, self.reviewed_by).user_name

    @property
    def work_date(self):
        return db.session.get(Attendance, self.attendance_id).work_date


class PermittedAdress(db.Model):
    """
    アクセスできるIPアドレス
    """

    __tablename__ = "accessable_adresses"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column()
    address: Mapped[str] = mapped_column()
