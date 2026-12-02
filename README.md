# DTVB STATS — prototype calendrier automatique

Socle technique pour la plateforme du Dijon Talant Volley-Ball, saison 2026–2027. Ce dépôt n'est pas encore un site en production et le flux MatchKOP pressenti n'a pas encore été validé depuis l'environnement de déploiement.

## Ce que contient cette version
- une première page web publique (`site/index.html`) ;
- un importeur iCalendar configurable, sans saisie manuelle ;
- dédoublonnage des événements par UID et tests automatisés ;
- publication planifiée via GitHub Actions et GitHub Pages ;
- scores laissés à `null` tant qu'une source de résultats distincte n'est pas vérifiée.

## Mise en route gratuite (sous réserve des quotas et conditions des services)
1. Créer un dépôt GitHub public nommé `dtvb-stats` et y pousser le contenu de ce dossier sur la branche `main`.
2. Dans **Settings → Secrets and variables → Actions**, créer le secret `DTVB_ICAL_URL` avec l'URL HTTPS du flux iCalendar après avoir vérifié qu'il fonctionne et que sa réutilisation est autorisée.
3. Dans **Settings → Pages**, choisir **GitHub Actions** comme source de publication.
4. Lancer **Actions → Importer le calendrier et publier DTVB STATS → Run workflow**. Ensuite, le calendrier est réimporté toutes les six heures et lors des mises à jour du dépôt.

Si le secret n'est pas configuré, l'import échoue volontairement : le site ne prétend pas disposer de données en direct.

## Vérification locale
Python 3.11+ :

```bash
python -m venv .venv
# Windows : .venv\\Scripts\\activate
# macOS/Linux : source .venv/bin/activate
pip install -r requirements.txt
python -m unittest discover -s tests -v
DTVB_ICAL_URL="https://adresse-du-flux-a-verifier" python importer.py
```

## Limites importantes
- Un flux iCalendar fournit principalement des événements, pas nécessairement les scores, classements ou feuilles de match.
- Les dates avec fuseau `TZID` ne sont pas encore normalisées ; les dates sans `Z` sont conservées sans fuseau explicite.
- Aucune statistique individuelle n'est importée dans cette version. Les informations privées, en particulier celles concernant les mineurs, doivent rester dans un espace authentifié distinct et ne pas être publiées sur GitHub Pages.
- Le connecteur de calendrier ne doit être activé qu'après validation du flux réel. La disponibilité d'un service gratuit, ses quotas et ses conditions peuvent changer : aucun coût de 0 € à vie ne peut être garanti.

## Prochain connecteur
Après validation de la source officielle des résultats, ajouter un importeur séparé avec traçabilité par match et tests. Ne calculer victoires, sets, points ou statistiques de joueurs qu'à partir de données effectivement publiées et vérifiées.
