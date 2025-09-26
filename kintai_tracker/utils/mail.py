import boto3
from botocore.exceptions import ClientError

from kintai_tracker import app


class Mail(object):
    def __init__(self, mail_adress: str) -> None:
        self.recipient = mail_adress
        self.app_name = app.config.get("APP_NAME")
        self.reply_to = app.config.get("USER_MAIL_REPLYTO_ADDRESS")

    # 本番環境でのみ実際にメールが送信される
    def send(self) -> bool:
        if app.config.get("ENV") == "production":
            client = boto3.client(
                "sesv2",
                aws_access_key_id=app.config.get("AWS_SES_ACCESS_KEY_ID"),
                aws_secret_access_key=app.config.get("AWS_SES_SECRET_ACCESS_KEY"),
                region_name=app.config.get("AWS_SES_REGION"),
            )

            # Try to send the email.
            try:
                response = client.send_email(
                    FromEmailAddress=app.config.get("USER_MAIL_FROM_ADDRESS"),
                    ReplyToAddresses=[self.reply_to],
                    FeedbackForwardingEmailAddress=app.config.get(
                        "USER_MAIL_FEEDBACK_ADDRESS"
                    ),
                    Destination={
                        "ToAddresses": [self.recipient],
                    },
                    Content={
                        "Simple": {
                            "Subject": {
                                "Charset": "utf-8",
                                "Data": self.subject,
                            },
                            "Body": {
                                "Text": {
                                    "Charset": "utf-8",
                                    "Data": self.body,
                                }
                            },
                        }
                    },
                )

            # Logging if something goes wrong.
            except ClientError as e:
                print("========================================")
                print("ClientError")
                print("========================================")
                app.logger.error(
                    "Code=%s\nMessage=%s\nRecipient=%s\nSubject=%s\nBody=%s\n",
                    e.response["Error"]["Code"],
                    e.response["Error"]["Message"],
                    self.recipient,
                    self.subject,
                    self.body,
                )
                result = False

            except Exception as e:
                print("========================================")
                print("Exception")
                print("========================================")
                app.logger.error(
                    "Error=%s\nRecipient=%s\nSubject=%s\nBody=%s\n",
                    e,
                    self.recipient,
                    self.subject,
                    self.body,
                )
                result = False

            else:
                result = True

            finally:
                return result

        # Development
        else:
            app.logger.info(
                "Mail sending started.\necipient=%s\nSubject=%s\nBody=%s\n",
                self.recipient,
                self.subject,
                self.body,
            )
            return True


class InviteMail(Mail):
    def __init__(self, mail_adress, password: str) -> None:
        super().__init__(mail_adress)
        self.subject = f"[{self.app_name}] アプリに招待されました"
        self.body = (
            f"{mail_adress} さま\n\n"
            f"KintaiTrackerに招待されました\n"
            "以下の仮パスワードを使ってお店の端末からアプリにログインしてください。\n"
            "～～～～～～～～～～～～～～～～～～\n"
            f" 仮パスワード：{password}\n"
            "～～～～～～～～～～～～～～～～～～\n"
            f"KintaiTrackerをどうぞよろしくお願いいたします。\n\n"
            "もしこのメールに心当たりがない場合はお手数ですが下記にご連絡ください。\n"
            f"{self.reply_to}\n"
        )


class InactivateMail(Mail):
    def __init__(self, mail_adress) -> None:
        super().__init__(mail_adress)
        self.subject = f"[{self.app_name}] アプリから退会しました"
        self.body = (
            f"{mail_adress} さま\n\n"
            f"KintaiTrackerを退会しました。\n"
            f"これまでKintaiTrackerをご利用いただき、ありがとうございました。\n\n"
            "もしこのメールに心当たりがない場合はお手数ですが下記にご連絡ください。\n"
            f"{self.reply_to}\n"
        )


class ReissuePasswordMail(Mail):
    def __init__(self, mail_adress, password: str) -> None:
        super().__init__(mail_adress)
        self.subject = f"[{self.app_name}] 仮パスワードを発行しました"
        self.body = (
            f"{mail_adress} さま\n\n"
            f"いつもKintaiTrackerをご利用いただきまして誠にありがとうございます。\n"
            "上記のメールアドレスにてご登録いただいておりますアカウントの仮パスワードを発行しました。\n"
            "～～～～～～～～～～～～～～～～～～\n"
            f" 仮パスワード：{password}\n"
            "～～～～～～～～～～～～～～～～～～\n"
            f"今後ともKintaiTrackerをよろしくお願いいたします。\n\n"
            "もしこのメールに心当たりがない場合はお手数ですが下記にご連絡ください。\n"
            f"{self.reply_to}\n"
        )


class ChangePasswordMail(Mail):
    def __init__(self, mail_adress) -> None:
        super().__init__(mail_adress)
        self.subject = f"[{self.app_name}] パスワードを変更しました"
        self.body = (
            f"{mail_adress} さま\n\n"
            f"いつもKintaiTrackerをご利用いただきまして誠にありがとうございます。\n"
            "上記のメールアドレスにてご登録いただいておりますパスワードの変更が完了しました。\n"
            f"今後ともKintaiTrackerをよろしくお願いいたします。\n\n"
            "もしこのメールに心当たりがない場合はお手数ですが下記にご連絡ください。\n"
            f"{self.reply_to}\n"
        )
