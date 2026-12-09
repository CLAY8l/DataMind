import smtplib
from email.message import EmailMessage

from app.config import Settings


class MailConfigurationError(RuntimeError):
    pass


def send_password_reset_email(
    email: str, reset_url: str, settings: Settings
) -> None:
    if not settings.smtp_host or not settings.smtp_from:
        raise MailConfigurationError(
            "Password recovery is unavailable until SMTP_HOST and SMTP_FROM are configured."
        )

    message = EmailMessage()
    message["Subject"] = "Reset your DataMind password"
    message["From"] = settings.smtp_from
    message["To"] = email
    message.set_content(
        "A password reset was requested for your DataMind account.\n\n"
        f"Use this link within {settings.password_reset_minutes} minutes:\n{reset_url}\n\n"
        "If you did not request this, you can ignore this email."
    )

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as client:
        if settings.smtp_starttls:
            client.starttls()
        if (
            settings.smtp_username
            and settings.smtp_password
            and settings.smtp_password.get_secret_value()
        ):
            client.login(
                settings.smtp_username,
                settings.smtp_password.get_secret_value(),
            )
        client.send_message(message)
