"""Importe un flux iCalendar public et exporte les rencontres en JSON."""
from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

OUT = Path("site/data/matches.json")


def unescape_ical(value: str) -> str:
    return (value.replace(r"\n", "\n").replace(r"\N", "\n")
                 .replace(r"\,", ",").replace(r"\;", ";").replace(r"\\", "\\"))


def parse_datetime(value: str) -> str | None:
    value = value.strip()
    for fmt in ("%Y%m%dT%H%M%SZ", "%Y%m%dT%H%M%S", "%Y%m%d"):
        try:
            dt = datetime.strptime(value, fmt)
            if fmt.endswith("Z"):
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.isoformat()
        except ValueError:
            continue
    return None


def extract_score(title: str, description: str) -> tuple[int | None, int | None]:
    """Récupère un score de sets explicite, sans en inventer."""
    # Priorité à une mention explicite dans la description.
    labelled = re.search(
        r"score(?:\s+final)?\s*[:：]\s*([0-3])\s*[-–—]\s*([0-3])",
        description,
        flags=re.IGNORECASE,
    )
    if labelled:
        return int(labelled.group(1)), int(labelled.group(2))

    # Certains événements MatchKOP placent le score directement dans le titre.
    in_title = re.search(r"(?<!\d)([0-3])\s*[-–—]\s*([0-3])(?!\d)", title)
    if in_title:
        return int(in_title.group(1)), int(in_title.group(2))

    return None, None


def parse_ics(raw: str) -> list[dict[str, Any]]:
    lines: list[str] = []
    for line in raw.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if line.startswith((" ", "\t")) and lines:
            lines[-1] += line[1:]
        else:
            lines.append(line)

    events_by_uid: dict[str, dict[str, Any]] = {}
    current: dict[str, str] | None = None
    for line in lines:
        if line == "BEGIN:VEVENT":
            current = {}
            continue
        if line == "END:VEVENT" and current is not None:
            uid = unescape_ical(current.get("UID", "")).strip()
            if uid:
                title = unescape_ical(current.get("SUMMARY", "Rencontre"))
                description = unescape_ical(current.get("DESCRIPTION", ""))
                home_score, away_score = extract_score(title, description)
                events_by_uid[uid] = {
                    "uid": uid,
                    "title": title,
                    "start": parse_datetime(current.get("DTSTART", "")),
                    "end": parse_datetime(current.get("DTEND", "")),
                    "location": unescape_ical(current.get("LOCATION", "")),
                    "description": description,
                    "home_score": home_score,
                    "away_score": away_score,
                    "source": "icalendar_configured_feed",
                }
            current = None
            continue
        if current is not None and ":" in line:
            key_part, value = line.split(":", 1)
            key = re.split(r";", key_part, maxsplit=1)[0].upper()
            if key in {"UID", "SUMMARY", "DTSTART", "DTEND", "LOCATION", "DESCRIPTION"}:
                current[key] = value
    return sorted(events_by_uid.values(), key=lambda event: event["start"] or "")


def main() -> None:
    url = os.getenv("DTVB_ICAL_URL", "").strip()
    if not url:
        raise SystemExit("DTVB_ICAL_URL n'est pas renseignée. Configurez le flux public vérifié.")
    if not url.startswith("https://"):
        raise SystemExit("Par sécurité, le flux doit utiliser HTTPS.")

    response = requests.get(
        url, timeout=30,
        headers={"User-Agent": "DTVB-STATS-calendar-importer/0.3"},
    )
    response.raise_for_status()
    events = parse_ics(response.text)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "source_url": url,
        "event_count": len(events),
        "events": events,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    scored = sum(e["home_score"] is not None and e["away_score"] is not None for e in events)
    print(f"{len(events)} rencontre(s) exportée(s) dans {OUT}")
    print(f"{scored} rencontre(s) avec score détecté")


if __name__ == "__main__":
    main()
