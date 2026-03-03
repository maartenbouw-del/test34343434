#!/usr/bin/env python3
"""
ABN AMRO Credit Ratings Monitor — GitHub Actions versie
========================================================
Checkt de credit ratings pagina en stuurt een e-mail bij wijzigingen.
De staat wordt opgeslagen in ratings_state.json en gecommit naar de repo.
"""

import requests
import json
import smtplib
import os
import sys
import logging
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from bs4 import BeautifulSoup
from pathlib import Path

URL = "https://www.abnamro.com/en/investor-relations/credit-ratings"
STATE_FILE = Path(__file__).parent / "ratings_state.json"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


def fetch_ratings() -> dict:
    """Haal de credit ratings tabel op van de ABN AMRO website."""
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )
    }

    response = requests.get(URL, headers=headers, timeout=30)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    table = soup.find("table")
    if not table:
        raise ValueError("Kan de ratings tabel niet vinden op de pagina")

    ratings = {}
    rows = table.find_all("tr")
    header_cells = rows[0].find_all(["th", "td"])
    agencies = [cell.get_text(strip=True) for cell in header_cells[1:]]

    for row in rows[1:]:
        cells = row.find_all(["th", "td"])
        if not cells:
            continue

        label = cells[0].get_text(strip=True)
        if not label:
            continue

        values = {}
        for i, cell in enumerate(cells[1:]):
            if i < len(agencies):
                link = cell.find("a")
                text = cell.get_text(strip=True)
                if link and link.get("href"):
                    values[agencies[i]] = {"text": text, "link": link["href"]}
                else:
                    values[agencies[i]] = {"text": text}

        ratings[label] = values

    return ratings


def load_previous_state() -> dict | None:
    if STATE_FILE.exists():
        with open(STATE_FILE, "r") as f:
            return json.load(f)
    return None


def save_state(ratings: dict) -> None:
    state = {
        "timestamp": datetime.now().isoformat(),
        "ratings": ratings,
    }
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)


def compare_ratings(old: dict, new: dict) -> list[str]:
    """Vergelijk oude en nieuwe ratings, geef lijst van veranderingen."""
    changes = []
    all_keys = set(list(old.keys()) + list(new.keys()))

    for key in sorted(all_keys):
        old_val = old.get(key, {})
        new_val = new.get(key, {})

        if old_val != new_val:
            all_agencies = set(list(old_val.keys()) + list(new_val.keys()))
            for agency in sorted(all_agencies):
                old_agency = old_val.get(agency, {})
                new_agency = new_val.get(agency, {})

                old_text = old_agency.get("text", "-") if isinstance(old_agency, dict) else str(old_agency)
                new_text = new_agency.get("text", "-") if isinstance(new_agency, dict) else str(new_agency)

                if old_text != new_text:
                    changes.append(f"  {key} [{agency}]: '{old_text}' -> '{new_text}'")

                old_link = old_agency.get("link", "") if isinstance(old_agency, dict) else ""
                new_link = new_agency.get("link", "") if isinstance(new_agency, dict) else ""
                if old_link != new_link and new_link:
                    changes.append(f"  {key} [{agency}]: nieuw rapport -> {new_link}")

    return changes


def format_ratings_overview(ratings: dict) -> str:
    lines = ["Huidige ABN AMRO Credit Ratings:", "=" * 50]
    for key, values in ratings.items():
        lines.append(f"\n{key}:")
        for agency, data in values.items():
            text = data.get("text", "-") if isinstance(data, dict) else str(data)
            lines.append(f"  {agency}: {text}")
    return "\n".join(lines)


def send_email(subject: str, body: str) -> None:
    """Stuur een notificatie e-mail via environment variables."""
    enabled = os.environ.get("EMAIL_ENABLED", "false").lower() == "true"
    if not enabled:
        logger.info("E-mail is uitgeschakeld (EMAIL_ENABLED != true)")
        return

    smtp_server = os.environ.get("SMTP_SERVER", "smtp.gmail.com")
    smtp_port = int(os.environ.get("SMTP_PORT", "587"))
    smtp_user = os.environ.get("SMTP_USER", "")
    smtp_password = os.environ.get("SMTP_PASSWORD", "")
    email_from = os.environ.get("EMAIL_FROM", smtp_user)
    email_to = os.environ.get("EMAIL_TO", smtp_user)

    if not smtp_user or not smtp_password:
        logger.warning("SMTP_USER of SMTP_PASSWORD niet ingesteld, e-mail overgeslagen.")
        return

    msg = MIMEMultipart()
    msg["From"] = email_from
    msg["To"] = email_to
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain", "utf-8"))

    try:
        with smtplib.SMTP(smtp_server, smtp_port) as server:
            server.starttls()
            server.login(smtp_user, smtp_password)
            server.send_message(msg)
        logger.info("E-mail verstuurd naar %s", email_to)
    except Exception as e:
        logger.error("Fout bij versturen e-mail: %s", e)


def main():
    logger.info("Start check van ABN AMRO credit ratings...")

    try:
        current_ratings = fetch_ratings()
    except Exception as e:
        logger.error("Fout bij ophalen pagina: %s", e)
        send_email(
            "⚠️ ABN AMRO Rating Monitor - Fout",
            f"Kon de credit ratings pagina niet ophalen.\n\nFout: {e}\nURL: {URL}",
        )
        sys.exit(1)

    previous_state = load_previous_state()

    if previous_state is None:
        save_state(current_ratings)
        logger.info("Eerste run: huidige staat opgeslagen.")
        logger.info("\n%s", format_ratings_overview(current_ratings))
        return

    changes = compare_ratings(previous_state["ratings"], current_ratings)

    if changes:
        logger.info("VERANDERINGEN GEDETECTEERD!")
        change_text = "\n".join(changes)
        logger.info("\n%s", change_text)

        body = (
            f"Er zijn veranderingen gedetecteerd op de ABN AMRO credit ratings pagina!\n\n"
            f"Tijdstip: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"URL: {URL}\n\n"
            f"Veranderingen:\n{change_text}\n\n"
            f"{format_ratings_overview(current_ratings)}"
        )
        send_email("🔔 ABN AMRO Credit Rating Wijziging!", body)
    else:
        logger.info("Geen veranderingen gedetecteerd (vorige check: %s)", previous_state["timestamp"])

    save_state(current_ratings)


if __name__ == "__main__":
    main()
