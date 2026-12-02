import requests
from collections import Counter

FEEDS = {
    "Femmes équipe 3 (PNF)": "https://matchkop.com/api/equipes/volley/dijon-talant-volley-ball-femmes-3/calendrier.ics",
    "Femmes (départemental)": "https://matchkop.com/api/equipes/volley/dijon-talant-volley-ball-femmes/calendrier.ics",
    "Femmes équipe 2": "https://matchkop.com/api/equipes/volley/dijon-talant-volley-ball-femmes-2/calendrier.ics",
    "Hommes équipe 4 (RMA)": "https://matchkop.com/api/equipes/volley/dijon-talant-volley-ball-hommes-4/calendrier.ics",
    "Hommes": "https://matchkop.com/api/equipes/volley/dijon-talant-volley-ball-hommes/calendrier.ics",
    "Hommes équipe 2": "https://matchkop.com/api/equipes/volley/dijon-talant-volley-ball-hommes-2/calendrier.ics",
    "Hommes équipe 3": "https://matchkop.com/api/equipes/volley/dijon-talant-volley-ball-hommes-3/calendrier.ics",
    "Filles M18 Access": "https://matchkop.com/api/equipes/volley/dijon-talant-volley-ball-u18-filles/calendrier.ics",
}

def unfold_ics(text):
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    result = []
    for line in lines:
        if line.startswith((" ", "\t")) and result:
            result[-1] += line[1:]
        else:
            result.append(line)
    return result

def get_field(block, field):
    prefix = field + ":"
    for line in block:
        if line.startswith(prefix):
            return line[len(prefix):].replace("\\n", " ").replace("\\,", ",").replace("\\;", ";")
    return ""

def main():
    print("Vérification des 8 calendriers publics MatchKOP\n")
    total = 0
    for label, url in FEEDS.items():
        try:
            response = requests.get(url, timeout=25)
            response.raise_for_status()
            lines = unfold_ics(response.text)
            blocks, current = [], []
            inside = False
            for line in lines:
                if line == "BEGIN:VEVENT":
                    current, inside = [], True
                elif line == "END:VEVENT":
                    blocks.append(current)
                    inside = False
                elif inside:
                    current.append(line)

            total += len(blocks)
            print(f"\n{label} : {len(blocks)} rencontre(s)")
            for block in blocks[:4]:
                date = get_field(block, "DTSTART")
                summary = get_field(block, "SUMMARY")
                description = get_field(block, "DESCRIPTION")
                print(f"  - {date} | {summary}")
                if description:
                    print(f"    Détail : {description[:180]}")
            if len(blocks) > 4:
                print(f"  ... et {len(blocks)-4} autre(s)")
        except Exception as exc:
            print(f"\n{label} : ERREUR - {exc}")
    print(f"\nTotal brut : {total} rencontre(s) (des doublons entre calendriers sont possibles).")

if __name__ == "__main__":
    main()
