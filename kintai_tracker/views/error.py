from flask import redirect, render_template, url_for
from werkzeug.exceptions import BadRequest, InternalServerError, NotFound

from kintai_tracker import app


# ===============================================================
# エラーハンドリング
# ===============================================================
@app.errorhandler(BadRequest)
@app.errorhandler(InternalServerError)
def error_handler(e):
    return render_template("error.html", title=app.config.get("APP_NAME"))


# ===============================================================
# エラーハンドリング
# 存在しないURLにアクセスしたらログインページにリダイレクトする
# ===============================================================
@app.errorhandler(NotFound)
def handle_not_found(e):
    return redirect(url_for("login"))
