import csv
from datetime import date, datetime, time

from dotenv import load_dotenv

load_dotenv()

from kintai_tracker import app, db
from kintai_tracker.models.models import Attendance, CorrectionRequest, User
from kintai_tracker.utils.security import Password


def parse_bool(value):
    return value.lower() in ("true", "1", "yes")


def parse_optional_time(value):
    return time.fromisoformat(value) if value else None


def parse_optional_datetime(value):
    print(f"parse_optional_datetime: {value}")
    return datetime.fromisoformat(value) if value else None


with app.app_context():
    db.drop_all()
    db.create_all()

    # ユーザー読み込み
    with open("./test_data/users.csv", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        users = []
        for row in reader:
            users.append(
                User(
                    id=int(row["id"]),
                    email=row["email"],
                    password=Password.hash(row["password"]),
                    last_name=row["last_name"],
                    first_name=row["first_name"],
                    is_admin=parse_bool(row["is_admin"]),
                    status=row["status"],
                    num_of_attendance=int(row["num_of_attendance"]),
                    is_at_work=parse_bool(row["is_at_work"]),
                    failed_attempts=int(row["failed_attempts"]),
                    is_locked=parse_bool(row["is_locked"]),
                    locked_until=int(row["locked_until"])
                    if row["locked_until"]
                    else None,
                )
            )
        db.session.add_all(users)
        db.session.commit()

    # 勤怠読み込み
    with open("./test_data/attendances.csv", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        attendances = []
        for row in reader:
            attendances.append(
                Attendance(
                    # id=int(row["id"]),
                    user_id=int(row["user_id"]),
                    work_date=date.fromisoformat(row["work_date"]),
                    clock_in_time=time.fromisoformat(row["clock_in_time"]),
                    clock_out_time=time.fromisoformat(row["clock_out_time"])
                    if row["clock_out_time"]
                    else None,
                )
            )
        db.session.add_all(attendances)
        db.session.commit()

    # 修正申請読み込み
    with open("./test_data/correction_requests.csv", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        requests = []
        for row in reader:
            requests.append(
                CorrectionRequest(
                    # id=int(row["id"]),
                    user_id=int(row["user_id"]),
                    attendance_id=int(row["attendance_id"]),
                    original_clock_in=time.fromisoformat(row["original_clock_in"]),
                    original_clock_out=parse_optional_time(row["original_clock_out"]),
                    corrected_clock_in=time.fromisoformat(row["corrected_clock_in"]),
                    corrected_clock_out=time.fromisoformat(row["corrected_clock_out"]),
                    reason=row["reason"],
                    status=row["status"],
                    submitted_at=date.fromisoformat(row["submitted_at"]),
                    reviewed_by=int(row["reviewed_by"]) if row["reviewed_by"] else None,
                    reviewed_at=datetime.fromisoformat(row["reviewed_at"])
                    if row["reviewed_at"] in (None, "")
                    else None,
                )
            )
        db.session.add_all(requests)
        db.session.commit()

    print("CSVからデータを読み込み、DBを初期化しました。")
