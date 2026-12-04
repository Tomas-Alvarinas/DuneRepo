"""Revisa si Showcase agregó funciones nuevas de Dune 3 y avisa por mail.

No usa IA: consulta la API de funciones y compara la fecha más lejana
con la guardada en state.json. Si hay fechas nuevas, manda un mail y
actualiza state.json (así avisa una sola vez por cada tanda nueva).

Variables de entorno:
  GMAIL_USER          cuenta de Gmail que envía (ej. tu_cuenta@gmail.com)
  GMAIL_APP_PASSWORD  contraseña de aplicación de esa cuenta
  MAIL_TO             destinatario (si falta, se usa GMAIL_USER)
  DRY_RUN=1           no manda mail ni guarda estado, solo imprime
"""
import json
import os
import smtplib
import sys
import urllib.request
from email.message import EmailMessage
from pathlib import Path

FILM_ID = 6079
API_URL = f"https://api.voyalcine.net/films/{FILM_ID}/tree/showcase"
PAGE_URL = f"https://entradas.todoshowcase.com/showcase/pelicula.aspx?filmid={FILM_ID}"
STATE = Path(__file__).with_name("state.json")


def fetch_days():
    req = urllib.request.Request(
        API_URL,
        headers={"User-Agent": "Mozilla/5.0", "Referer": "https://entradas.todoshowcase.com/"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    return data.get("days") or {}


def ddmm(iso):
    y, m, d = iso.split("-")
    return f"{d}/{m}"


def describe(days, dates):
    lines = []
    for date in dates:
        lines.append(f"\n=== {ddmm(date)} ===")
        for cine in days[date]:
            lines.append(f"  {cine['name']}")
            for fmt in cine.get("formats", []):
                horas = ", ".join(p["showTime"] for p in fmt.get("performances", []))
                lines.append(f"    {fmt['formatDescription']}: {horas}")
    return "\n".join(lines)


def send_mail(subject, body):
    user = os.environ["GMAIL_USER"]
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = user
    msg["To"] = os.environ.get("MAIL_TO") or user
    msg.set_content(body)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
        s.login(user, os.environ["GMAIL_APP_PASSWORD"])
        s.send_message(msg)


def main():
    dry = os.environ.get("DRY_RUN") == "1"
    last = json.loads(STATE.read_text())["last_date"]
    days = fetch_days()
    if not days:
        print("La API no devolvió funciones.")
        return 0
    new = sorted(d for d in days if d > last)
    if not new:
        print(f"Sin cambios: la última función sigue siendo el {ddmm(max(days))}.")
        return 0

    subject = f"Dune 3: nuevas funciones en Showcase hasta el {ddmm(new[-1])}"
    body = (
        f"Showcase agregó funciones de Dune 3 después del {ddmm(last)}.\n"
        f"{describe(days, new)}\n\nComprar entradas: {PAGE_URL}\n"
    )
    print(subject)
    print(body)
    if dry:
        return 0
    send_mail(subject, body)
    STATE.write_text(json.dumps({"last_date": new[-1]}) + "\n")
    print("Mail enviado y estado actualizado.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
