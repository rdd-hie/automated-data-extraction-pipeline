import csv
import os
import smtplib
from email.message import EmailMessage
from pathlib import Path

DATA_DIR = Path("data_clean")


def main():
    email_user = os.getenv("ALERT_EMAIL_USER")
    email_pass = os.getenv("ALERT_EMAIL_APP_PASSWORD")
    email_to = os.getenv("ALERT_EMAIL_TO")

    if not all([email_user, email_pass, email_to]):
        print("[SKIP] Email secrets not set. Skipping email alert.")
        return

    change_files = sorted(DATA_DIR.glob("changes_*.csv"))
    if not change_files:
        print("[SKIP] No changes CSV found.")
        return

    latest_file = change_files[-1]
    with latest_file.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    if not rows:
        print(f"[INFO] 0 changes in {latest_file.name}. No email sent.")
        return

    lines = [f"Competitor Alert Report ({latest_file.stem.replace('changes_', '')})", ""]
    for r in rows[:30]:
        lines.append(
            f"[{r['event']}] {r['store']} | {r['product']}: {r['old_value']} -> {r['new_value']}"
        )

    msg = EmailMessage()
    msg["Subject"] = f"Competitor Monitor: {len(rows)} Price/Stock Changes Detected"
    msg["From"] = email_user
    msg["To"] = email_to
    msg.set_content("\n".join(lines))
    msg.add_attachment(
        latest_file.read_bytes(),
        maintype="text",
        subtype="csv",
        filename=latest_file.name,
    )

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login(email_user, email_pass)
        smtp.send_message(msg)

    print(f"[SENT] Alert email delivered to {email_to} ({len(rows)} changes).")


if __name__ == "__main__":
    main()
