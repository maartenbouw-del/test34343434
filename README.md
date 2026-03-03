# ABN AMRO Credit Rating Monitor

Automatische monitoring van de [ABN AMRO credit ratings pagina](https://www.abnamro.com/en/investor-relations/credit-ratings). Draait elke 6 uur via GitHub Actions en stuurt een e-mail als er iets verandert.

## Wat wordt gemonitord?

- Ratings van S&P, Moody's, Fitch en DBRS
- Outlooks (Stable/Positive/Negative)
- Nieuwe research rapporten

## Setup (5 minuten)

### 1. Maak een GitHub repo

- Ga naar [github.com/new](https://github.com/new)
- Maak een **private** repository aan (bijv. `abnamro-rating-monitor`)
- Upload alle bestanden uit deze map naar de repo

### 2. Stel e-mail secrets in

Ga naar je repo → **Settings** → **Secrets and variables** → **Actions** → **New repository secret**

Voeg deze secrets toe:

| Secret | Waarde |
|---|---|
| `EMAIL_ENABLED` | `true` |
| `SMTP_SERVER` | `smtp.gmail.com` |
| `SMTP_PORT` | `587` |
| `SMTP_USER` | je Gmail-adres |
| `SMTP_PASSWORD` | je Gmail App Password (zie onder) |
| `EMAIL_FROM` | je Gmail-adres |
| `EMAIL_TO` | het adres waar je notificaties wilt ontvangen |

### 3. Gmail App Password aanmaken

1. Ga naar [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)
2. Log in en kies **App passwords**
3. Maak een nieuw wachtwoord aan (noem het bijv. "Rating Monitor")
4. Kopieer het 16-cijferige wachtwoord → gebruik dit als `SMTP_PASSWORD`

> **Let op:** Je hebt 2-stapsverificatie nodig om App Passwords te kunnen aanmaken.

### 4. Eerste run

- Ga naar je repo → **Actions** → **Check ABN AMRO Credit Ratings**
- Klik op **Run workflow** → **Run workflow**
- De eerste run slaat de huidige staat op. Vanaf nu krijg je een e-mail bij elke wijziging.

## Structuur

```
.github/workflows/check-ratings.yml   ← GitHub Actions workflow
check_ratings.py                       ← Het monitoring script
requirements.txt                       ← Python dependencies
ratings_state.json                     ← Wordt automatisch aangemaakt
README.md                              ← Dit bestand
```

## Frequentie aanpassen

In `.github/workflows/check-ratings.yml` kun je het cron-schema wijzigen:

```yaml
# Elk uur
- cron: "0 * * * *"

# Elke 6 uur (standaard)
- cron: "0 */6 * * *"

# Elke dag om 9:00 UTC
- cron: "0 9 * * *"
```

## Kosten

Gratis. GitHub Actions biedt 2.000 minuten per maand voor private repos. Dit script gebruikt ~1 minuut per run × 4 runs per dag = ~120 minuten per maand.
