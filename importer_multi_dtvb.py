#!/usr/bin/env python3
# Import multi-calendriers MatchKOP pour DTVB.
# Produit site/data/matches_multi.json sans modifier matches.json.

import json
import re
import html
from pathlib import Path
from datetime import datetime, timezone
import requests

FEEDS = [
    ("Femmes équipe 3", "https://matchkop.com/api/equipes/volley/dijon-talant-volley-ball-femmes-3/calendrier.ics"),
    ("Femmes", "https://matchkop.com/api/equipes/volley/dijon-talant-volley-ball-femmes/calendrier.ics"),
    ("Femmes équipe 2", "https://matchkop.com/api/equipes/volley/dijon-talant-volley-ball-femmes-2/calendrier.ics"),
    ("Hommes équipe 4", "https://matchkop.com/api/equipes/volley/dijon-talant-volley-ball-hommes-4/calendrier.ics"),
    ("Hommes", "https://matchkop.com/api/equipes/volley/dijon-talant-volley-ball-hommes/calendrier.ics"),
    ("Hommes équipe 2", "https://matchkop.com/api/equipes/volley/dijon-talant-volley-ball-hommes-2/calendrier.ics"),
    ("Hommes équipe 3", "https://matchkop.com/api/equipes/volley/dijon-talant-volley-ball-hommes-3/calendrier.ics"),
    ("Filles M18 Access", "https://matchkop.com/api/equipes/volley/dijon-talant-volley-ball-u18-filles/calendrier.ics"),
]

def unfold_ics(text):
    # Les lignes ICS longues sont parfois réparties sur plusieurs lignes.
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out = []
    for line in lines:
        if line.startswith((" ", "\t")) and out:
            out[-1] += line[1:]
        else:
            out.append(line)
    return out

def unescape_ics(value):
    value = value.replace(r"\n", "\n").replace(r"\,", ",")
    value = value.replace(r"\;", ";").replace(r"\\", "\\")
    return html.unescape(value)

def parse_datetime(value):
    value = value.strip()
    if re.fullmatch(r"\d{8}", value):
        return datetime.strptime(value, "%Y%m%d").isoformat()
    if re.fullmatch(r"\d{8}T\d{6}Z", value):
        return datetime.strptime(value, "%Y%m%dT%H%M%SZ").replace(
            tzinfo=timezone.utc
        ).isoformat()
    if re.fullmatch(r"\d{8}T\d{6}", value):
        return datetime.strptime(value, "%Y%m%dT%H%M%S").isoformat()
    return value

def field_value(line):
    return line.split(":", 1)[1] if ":" in line else ""

def classify(description, summary):
    text = (description + " " + summary).casefold()
    rules = [
        ("PNF", r"pr[eé]national\s+f[eé]minine"),
        ("RFA", r"r[eé]gionale\s+f[eé]minine"),
        ("Départemental féminin 1", r"championnat\s+d[eé]partemental\s+f[eé]minin"),
        ("Départemental féminin 2", r"championnat\s+d[eé]partemental\s+f[eé]minin"),
        ("PH1", r"poule\s*1\s*haute\s*phase\s*1"),
        ("PH3", r"poule\s*3\s*haute\s*phase\s*1"),
        ("PH4", r"poule\s*4\s*haute\s*phase\s*1"),
        ("DMA", r"championnat\s+d[eé]partemental\s+masculin\s*-\s*poule\s*a"),
        ("RMA", r"r[eé]gionale\s+masculine\s*-\s*poule\s*a"),
        ("DMB", r"championnat\s+d[eé]partemental\s+masculin\s*-\s*poule\s*b"),
        ("F8B", r"m18\s+f[eé]minin\s+access"),
    ]
    for label, pattern in rules:
        if re.search(pattern, text, re.I):
            if label == "Départemental féminin 1":
                # L'équipe 1 ou 2 est identifiée dans l'intitulé de la rencontre.
                if re.search(r"dijon\s+talant\s+volley[- ]ball\s+2", summary, re.I):
                    return "Départemental féminin 2"
                return "Départemental féminin 1"
            return label
    return "À classer"

def parse_events(ics_text, calendar_name):
    events = []
    current = None
    for line in unfold_ics(ics_text):
        if line == "BEGIN:VEVENT":
            current = {}
        elif line == "END:VEVENT" and current is not None:
            summary = unescape_ics(current.get("SUMMARY", ""))
            description = unescape_ics(current.get("DESCRIPTION", ""))
            start = current.get("DTSTART", "")
            uid = current.get("UID", "")
            url_match = re.search(r"https?://[^\s<>]+", description)
            match_url = url_match.group(0).rstrip(".,)") if url_match else ""
            score_match = re.search(r"(\d)\s*[–-]\s*(\d)", summary)
            if not score_match:
                score_match = re.search(r"Score\s+final\s*:\s*(\d)\s*[–-]\s*(\d)", description, re.I)
            home_score = int(score_match.group(1)) if score_match else None
            away_score = int(score_match.group(2)) if score_match else None
            events.append({
                "uid": uid,
                "date": parse_datetime(start),
                "summary": summary,
                "description": description,
                "location": unescape_ics(current.get("LOCATION", "")),
                "calendar": calendar_name,
                "competition": classify(description, summary),
                "home_score": home_score,
                "away_score": away_score,
                "match_url": match_url,
            })
            current = None
        elif current is not None and ":" in line:
            key = line.split(":", 1)[0].split(";", 1)[0]
            current[key] = field_value(line)
    return events

def dedup_key(event):
    if event["uid"]:
        return "uid:" + event["uid"]
    if event["match_url"]:
        return "url:" + event["match_url"]
    return "fallback:" + event["date"] + "|" + event["summary"]

def main():
    all_events = []
    failures = []
    for name, url in FEEDS:
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            events = parse_events(response.text, name)
            print(f"{name} : {len(events)} rencontre(s)")
            all_events.extend(events)
        except Exception as exc:
            failures.append({"calendar": name, "error": str(exc)})
            print(f"{name} : ERREUR - {exc}")

    unique = {}
    for event in all_events:
        key = dedup_key(event)
        if key not in unique:
            unique[key] = event
        else:
            # Préserve l'événement le plus renseigné (score/description).
            old = unique[key]
            if (event["home_score"] is not None and old["home_score"] is None) or len(event["description"]) > len(old["description"]):
                unique[key] = event

    events = sorted(unique.values(), key=lambda e: e["date"])
    counts = {}
    for event in events:
        counts[event["competition"]] = counts.get(event["competition"], 0) + 1

    output = {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "source": "Calendriers publics MatchKOP DTVB",
        "calendar_count": len(FEEDS),
        "raw_event_count": len(all_events),
        "event_count": len(events),
        "competition_counts": counts,
        "failures": failures,
        "events": events,
    }

    target = Path("site") / "data" / "matches_multi.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\nBilan après dédoublonnage :")
    print(f"  Rencontres brutes : {len(all_events)}")
    print(f"  Rencontres uniques : {len(events)}")
    print("  Répartition par compétition :")
    for competition, count in sorted(counts.items()):
        print(f"    {competition} : {count}")
    print(f"\nFichier créé : {target}")
    if failures:
        print("\nAttention : certains calendriers n'ont pas pu être téléchargés.")

if __name__ == "__main__":
    main()
