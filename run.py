from dotenv import load_dotenv

from kintai_tracker import app

if __name__ == "__main__":
    # .envを読み込む
    load_dotenv()

    # アプリを実行
    app.run()
