# -*- coding: utf-8 -*-
"""
Actualise les classements publics MatchKOP du DTVB.
Produit site/data/standings.json.
Les classements sont ceux publiés par MatchKOP (non officiels).
"""
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import requests
from bs4 import BeautifulSoup

COMPETITIONS = [
    {
        "code": "PNF",
        "name": "Pré-nationale féminine",
        "url": "https://matchkop.com/volley/competition/prenational-feminine-volley-2026-2027",
    },
    {
        "code": "RFA",
        "name": "Régionale féminine — Poule A",
        "url": "https://matchkop.com/volley/equipe/volley-club-maconnais-femmes",
    },
    {
        "code": "Départemental féminin",
        "name": "Championnat Départemental féminin (équipes 1 et 2)",
        "url": "https://matchkop.com/volley/competition/championnat-departemental-feminin-volley-2026-2027",
    },
    {
        "code": "DMA",
        "name": "Départemental masculin — Poule A",
        "url": "https://matchkop.com/volley/competition/championnat-departemental-masculin-poule-a-volley-2026-2027",
    },
    {
        "code": "RMA",
        "name": "Régionale masculine — Poule A",
        "url": "https://matchkop.com/volley/competition/regionale-masculine-poule-a-volley-2026-2027",
    },
    {
        "code": "DMB",
        "name": "Départemental masculin — Poule B",
        "url": "https://matchkop.com/volley/equipe/dijon-talant-volley-ball-hommes-2",
    },
    {
        "code": "F8B",
        "name": "M18 féminin Access — Phase 1 — Poule B",
        "url": "https://matchkop.com/volley/competition/m18-feminin-access-phase-1-poule-b-volley-2026-2027",
    },
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; DTVBStats/1.0; public-data-importer)"
}

def clean(text):
    return re.sub(r"\s+", " ", text or "").strip()

def fetch_standings(item, session):
    response = session.get(item["url"], timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")

    # Cherche la table dont les en-têtes sont Rang, Équipe, J, V, D.
    target = None
    for table in soup.find_all("table"):
        headers = [clean(th.get_text(" ", strip=True)).casefold()
                   for th in table.find_all("th")]
        joined = " ".join(headers)
        if "rang" in joined and "équipe" in joined and "victoires" in joined and "défaites" in joined:
            target = table
            break

    if target is None:
        raise ValueError("Tableau de classement introuvable sur la page")

    rows = []
    for tr in target.find_all("tr"):
        cells = [clean(cell.get_text(" ", strip=True))
                 for cell in tr.find_all(["th", "td"])]
        if len(cells) < 5:
            continue
        if cells[0].casefold() == "rang":
            continue
        # Format MatchKOP : Rang | Équipe | J | V | D
        try:
            played = int(cells[2])
            wins = int(cells[3])
            losses = int(cells[4])
        except (ValueError, IndexError):
            continue
        rows.append({
            "rank": cells[0],
            "team": cells[1],
            "played": played,
            "wins": wins,
            "losses": losses,
        })

    if not rows:
        raise ValueError("Le tableau a été trouvé mais aucune ligne n'a été lue")

    text = clean(soup.get_text(" ", strip=True))
    date_match = re.search(
        r"Classement calculé par MatchKOP le ([0-9]{1,2} [a-zéû]+ 20[0-9]{2})",
        text,
        re.IGNORECASE,
    )
    calculated_at = date_match.group(1) if date_match else "Date non indiquée"

    return {
        **item,
        "calculated_at": calculated_at,
        "rows": rows,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "status": "ok",
    }

def main():
    session = requests.Session()
    session.headers.update(HEADERS)

    results = []
    errors = []
    for item in COMPETITIONS:
        try:
            data = fetch_standings(item, session)
            results.append(data)
            print(f"{item['code']} : {len(data['rows'])} équipes — classement du {data['calculated_at']}")
        except Exception as exc:
            errors.append({"code": item["code"], "url": item["url"], "error": str(exc)})
            print(f"{item['code']} : ERREUR — {exc}")

    output = {
        "source": "MatchKOP — classements publics non officiels",
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "competition_count": len(results),
        "competitions": results,
        "errors": errors,
    }

    target = Path("site") / "data" / "standings.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\n{len(results)} classement(s) récupéré(s) sur {len(COMPETITIONS)}.")
    print(f"Fichier créé : {target}")
    if errors:
        print("Attention : au moins un classement n'a pas pu être actualisé.")

if __name__ == "__main__":
    main()
