#!/usr/bin/env python3
"""Agent de watchlist boursière : cours en direct, regroupement par secteur,
comparaison avec les zones d'achat définies dans watchlist.json.

Utilisation :
    python watchlist.py                  # tableau dans le terminal
    python watchlist.py --watch 60       # rafraîchit le tableau toutes les 60 s
    python watchlist.py --serve          # tableau de bord web sur http://localhost:8765
    python watchlist.py --json           # sortie JSON (pour l'agent Claude ou un script)
    python watchlist.py --demo           # sans réseau : utilise les cours de référence

Bibliothèque standard Python uniquement (3.9+). Source des cours : Yahoo Finance
(données gratuites, en léger différé selon la place de cotation).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ICI = Path(__file__).resolve().parent
CONFIG = ICI / "watchlist.json"
DASHBOARD = ICI / "dashboard.html"
HOTES = ("query1.finance.yahoo.com", "query2.finance.yahoo.com")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"

STATUTS = {
    "sous_forte": ("Sous la zone forte", "Prix sous la zone forte : vérifier que la thèse tient"),
    "forte": ("Zone forte", "Zone d'achat agressive"),
    "achat": ("Zone d'achat", "Zone d'achat intéressante"),
    "proche": ("Proche", "À moins de {p} % de la zone d'achat"),
    "au_dessus": ("Au-dessus", "Attendre un repli"),
    "inconnu": ("Indisponible", "Cours non récupéré"),
}


# --------------------------------------------------------------------------- données
def charger_config(chemin: Path = CONFIG) -> dict:
    with open(chemin, encoding="utf-8") as f:
        return json.load(f)


def telecharger(ticker: str) -> dict:
    """Historique quotidien sur 1 an + cours courant depuis l'API chart de Yahoo.
    Yahoo limite fortement le débit (HTTP 429) : on alterne les deux hôtes et on réessaie avec un délai croissant."""
    derniere_erreur = None
    for essai in range(4):
        hote = HOTES[essai % 2]
        url = f"https://{hote}/v8/finance/chart/{urllib.request.quote(ticker)}?range=1y&interval=1d"
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*", "Accept-Language": "en-US,en;q=0.9"})
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                data = json.load(r)
            res = data["chart"]["result"][0]
            closes = [c for c in res["indicators"]["quote"][0]["close"] if c is not None]
            return {"meta": res["meta"], "closes": closes}
        except urllib.error.HTTPError as e:
            derniere_erreur = e
            if e.code not in (429, 500, 502, 503):
                break
            time.sleep(2 * (essai + 1))
        except (urllib.error.URLError, KeyError, IndexError, TypeError, ValueError) as e:
            derniere_erreur = e
            time.sleep(1)
    raise RuntimeError(f"{ticker}: {derniere_erreur}")


def donnees_demo(societe: dict) -> dict:
    p = societe["cours_reference"]
    return {
        "meta": {"regularMarketPrice": p, "currency": societe["devise"],
                 "regularMarketTime": int(time.time())},
        "closes": [p] * 200,
    }


# --------------------------------------------------------------------------- calculs
def moyenne(valeurs: list[float], n: int) -> float | None:
    return sum(valeurs[-n:]) / n if len(valeurs) >= n else None


def rsi(closes: list[float], n: int = 14) -> float | None:
    if len(closes) <= n:
        return None
    gains = pertes = 0.0
    for a, b in zip(closes[-n - 1:-1], closes[-n:]):
        d = b - a
        gains += max(d, 0)
        pertes += max(-d, 0)
    if pertes == 0:
        return 100.0 if gains else 50.0
    return 100 - 100 / (1 + gains / pertes)


def statut(prix: float, zones: dict, proximite: float) -> str:
    (a_bas, a_haut), (f_bas, f_haut) = zones["achat"], zones["forte"]
    if prix < f_bas:
        return "sous_forte"
    if prix <= f_haut:
        return "forte"
    if prix <= a_haut:
        return "achat"
    if prix <= a_haut * (1 + proximite / 100):
        return "proche"
    return "au_dessus"


def analyser(societe: dict, brut: dict | None, proximite: float, erreur: str | None = None) -> dict:
    ligne = {k: societe[k] for k in ("nom", "ticker", "devise", "zones", "these")}
    if brut is None:
        return {**ligne, "statut": "inconnu", "erreur": erreur}
    meta, closes = brut["meta"], brut["closes"]
    prix = meta.get("regularMarketPrice") or (closes[-1] if closes else None)
    if prix is None:
        return {**ligne, "statut": "inconnu", "erreur": "pas de cours"}
    # La dernière barre quotidienne porte le cours du jour : la clôture de la veille est l'avant-dernière.
    # (chartPreviousClose ne convient pas : avec range=1y c'est la clôture d'il y a un an.)
    veille = None
    if len(closes) >= 2:
        veille = closes[-2] if abs(closes[-1] - prix) / prix < 0.002 else closes[-1]
    haut52 = meta.get("fiftyTwoWeekHigh") or (max(closes) if closes else prix)
    bas52 = meta.get("fiftyTwoWeekLow") or (min(closes) if closes else prix)
    a_haut = societe["zones"]["achat"][1]
    ts = meta.get("regularMarketTime")
    return {
        **ligne,
        "devise": meta.get("currency") or societe["devise"],
        "prix": prix,
        "variation_pct": (prix / veille - 1) * 100 if veille else None,
        "haut_52s": haut52,
        "bas_52s": bas52,
        "depuis_haut_pct": (prix / haut52 - 1) * 100 if haut52 else None,
        "mm50": moyenne(closes, 50),
        "mm200": moyenne(closes, 200),
        "rsi14": rsi(closes),
        "ecart_zone_pct": (a_haut / prix - 1) * 100,  # baisse nécessaire pour entrer en zone (négatif = au-dessus)
        "statut": statut(prix, societe["zones"], proximite),
        "horodatage": datetime.fromtimestamp(ts, timezone.utc).isoformat() if ts else None,
        "serie": [round(c, 2) for c in closes[-126:]],  # ~6 mois de clôtures pour le graphique
    }


def snapshot(config: dict, demo: bool = False) -> dict:
    proximite = config.get("proximite_pct", 5)
    societes = [(s["nom"], soc) for s in config["secteurs"] for soc in s["societes"]]

    def traiter(item):
        _, soc = item
        if demo:
            return analyser(soc, donnees_demo(soc), proximite)
        try:
            return analyser(soc, telecharger(soc["ticker"]), proximite)
        except RuntimeError as e:
            return analyser(soc, None, proximite, str(e))

    # Séquentiel avec une courte pause : Yahoo bloque les rafales de requêtes parallèles.
    resultats = []
    for i, item in enumerate(societes):
        if i and not demo:
            time.sleep(0.8)
        resultats.append(traiter(item))

    secteurs, i = [], 0
    for s in config["secteurs"]:
        lignes = resultats[i:i + len(s["societes"])]
        i += len(s["societes"])
        secteurs.append({"nom": s["nom"], "societes": lignes})
    return {
        "genere_le": datetime.now(timezone.utc).isoformat(),
        "demo": demo,
        "proximite_pct": proximite,
        "statuts": {k: {"libelle": v[0], "description": v[1].format(p=proximite)} for k, v in STATUTS.items()},
        "secteurs": secteurs,
    }


# --------------------------------------------------------------------------- rapport de clôture
RANG = {"sous_forte": 0, "forte": 1, "achat": 2, "proche": 3, "au_dessus": 4}
SEUIL_MOUVEMENT = 3.0  # variation journalière (en %) qui déclenche une alerte


def alertes(snap: dict, precedent: dict) -> list[dict]:
    """Changements de statut depuis la dernière clôture enregistrée, et fortes variations du jour."""
    libelles = {k: v["libelle"] for k, v in snap["statuts"].items()}
    avant = precedent.get("statuts", {})
    res = []
    for sect in snap["secteurs"]:
        for l in sect["societes"]:
            st, ancien = l["statut"], avant.get(l["ticker"])
            if st == "inconnu":
                continue
            if ancien and ancien != st and ancien in RANG:
                entre = RANG[st] < RANG[ancien]
                res.append({"ticker": l["ticker"], "nom": l["nom"], "type": "entree" if entre else "sortie",
                            "texte": f"{l['nom']} passe de « {libelles[ancien]} » à « {libelles[st]} »"})
            elif ancien is None and precedent:
                res.append({"ticker": l["ticker"], "nom": l["nom"], "type": "nouveau",
                            "texte": f"{l['nom']} ajouté à la watchlist ({libelles[st]})"})
            v = l.get("variation_pct")
            if v is not None and abs(v) >= SEUIL_MOUVEMENT:
                res.append({"ticker": l["ticker"], "nom": l["nom"], "type": "hausse" if v > 0 else "baisse",
                            "texte": f"{l['nom']} {'+' if v > 0 else ''}{v:.1f} % sur la séance".replace(".", ",")})
    return res


def resume_texte(snap: dict) -> str:
    """Résumé d'une ligne, pour la notification."""
    lignes = [l for s in snap["secteurs"] for l in s["societes"]]
    en_zone = [l["nom"] for l in lignes if l["statut"] in ("forte", "achat", "sous_forte")]
    proches = [l["nom"] for l in lignes if l["statut"] == "proche"]
    parts = []
    if snap.get("alertes"):
        parts.append(" ; ".join(a["texte"] for a in snap["alertes"]))
    parts.append(f"En zone d'achat : {', '.join(en_zone) or 'aucun'}")
    if proches:
        parts.append(f"Proches : {', '.join(proches)}")
    return ". ".join(parts) + "."


def ecrire_rapport(snap: dict, sortie: Path, etat: Path) -> str:
    precedent = json.loads(etat.read_text(encoding="utf-8")) if etat.exists() else {}
    snap["alertes"] = alertes(snap, precedent)
    snap["precedente_cloture"] = precedent.get("date")
    html = DASHBOARD.read_text(encoding="utf-8")
    donnees = json.dumps(snap, ensure_ascii=False).replace("</", "<\\/")
    html = html.replace("</head>", f"<script>window.SNAPSHOT = {donnees};</script>\n</head>", 1)
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(html, encoding="utf-8")
    lignes = [l for s in snap["secteurs"] for l in s["societes"] if l["statut"] != "inconnu"]
    if lignes:  # n'écrase pas l'état si aucun cours n'a été récupéré
        etat.parent.mkdir(parents=True, exist_ok=True)
        etat.write_text(json.dumps({
            "date": snap["genere_le"],
            "statuts": {**precedent.get("statuts", {}), **{l["ticker"]: l["statut"] for l in lignes}},
            "prix": {**precedent.get("prix", {}), **{l["ticker"]: l["prix"] for l in lignes}},
        }, ensure_ascii=False, indent=2), encoding="utf-8")
    return resume_texte(snap)


# --------------------------------------------------------------------------- terminal
SYMBOLES = {"USD": "$", "EUR": "€", "GBP": "£", "CHF": "Fr", "JPY": "¥"}
COULEURS = {"sous_forte": "35", "forte": "32;1", "achat": "32", "proche": "33", "au_dessus": "37", "inconnu": "31"}


def fmt(x, dec=2, signe=False):
    if x is None:
        return "—"
    s = f"{x:+,.{dec}f}" if signe else f"{x:,.{dec}f}"
    return s.replace(",", " ").replace(".", ",")


def afficher(snap: dict, couleur: bool = True) -> None:
    c = (lambda code, t: f"\033[{code}m{t}\033[0m") if couleur else (lambda code, t: t)
    print(c("1", f"WATCHLIST — {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}" + ("  [DÉMO]" if snap["demo"] else "")))
    entete = f"{'Société':<20}{'Ticker':<8}{'Cours':>11}{'Var. j':>9}{'vs +haut':>10}{'Zone achat':>17}{'Zone forte':>17}{'Écart':>9}  Statut"
    for sect in snap["secteurs"]:
        print()
        print(c("36;1", f"■ {sect['nom']}"))
        print(c("2", entete))
        for l in sect["societes"]:
            za, zf = l["zones"]["achat"], l["zones"]["forte"]
            lib = snap["statuts"][l["statut"]]["libelle"]
            if l["statut"] == "inconnu":
                print(f"{l['nom'][:19]:<20}{l['ticker']:<8}" + c("31", f"  erreur : {l.get('erreur')}"))
                continue
            var = l["variation_pct"]
            var_txt = fmt(var, 2, True) + "%" if var is not None else "—"
            var_txt = c("32" if (var or 0) >= 0 else "31", f"{var_txt:>9}")
            sym = SYMBOLES.get(l["devise"], l["devise"])
            print(f"{l['nom'][:19]:<20}{l['ticker']:<8}{fmt(l['prix']):>8} {sym:<2}"
                  f"{var_txt}{fmt(l['depuis_haut_pct'], 1, True) + '%':>10}"
                  f"{fmt(za[0],0) + '–' + fmt(za[1],0):>17}{fmt(zf[0],0) + '–' + fmt(zf[1],0):>17}"
                  f"{fmt(l['ecart_zone_pct'], 1, True) + '%':>9}  " + c(COULEURS[l["statut"]], lib))
    print()
    print(c("2", "Écart = variation nécessaire pour atteindre le haut de la zone d'achat (0 ou + = déjà dedans)."))


# --------------------------------------------------------------------------- serveur web
def servir(port: int, demo: bool) -> None:
    cache = {"t": 0.0, "snap": None}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _envoyer(self, code, corps: bytes, ctype: str):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(corps)

        def do_GET(self):
            if self.path.startswith("/api/quotes"):
                if time.time() - cache["t"] > 20 or cache["snap"] is None:  # au plus 1 appel Yahoo / 20 s
                    cache["snap"] = snapshot(charger_config(), demo)
                    cache["t"] = time.time()
                self._envoyer(200, json.dumps(cache["snap"]).encode(), "application/json; charset=utf-8")
            elif self.path in ("/", "/index.html"):
                self._envoyer(200, DASHBOARD.read_bytes(), "text/html; charset=utf-8")
            else:
                self._envoyer(404, b"not found", "text/plain")

    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Tableau de bord : http://localhost:{port}  (Ctrl+C pour arrêter)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


# --------------------------------------------------------------------------- main
def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Watchlist boursière par secteur avec zones d'achat")
    p.add_argument("--watch", type=int, metavar="SEC", help="rafraîchit le tableau toutes les SEC secondes")
    p.add_argument("--serve", nargs="?", const=8765, type=int, metavar="PORT", help="lance le tableau de bord web")
    p.add_argument("--json", action="store_true", help="sortie JSON")
    p.add_argument("--demo", action="store_true", help="sans réseau, utilise les cours de référence")
    p.add_argument("--rapport", type=Path, metavar="HTML", help="écrit un rapport de clôture HTML autonome")
    p.add_argument("--etat", type=Path, default=ICI / "data" / "derniere_cloture.json",
                   help="état de la clôture précédente (pour détecter les changements de zone)")
    a = p.parse_args(argv)

    if a.rapport:
        snap = snapshot(charger_config(), a.demo)
        print(ecrire_rapport(snap, a.rapport, a.etat))
        return 0 if any(l["statut"] != "inconnu" for s in snap["secteurs"] for l in s["societes"]) else 1

    if a.serve:
        servir(a.serve, a.demo)
        return 0
    couleur = sys.stdout.isatty() and os.environ.get("NO_COLOR") is None
    while True:
        snap = snapshot(charger_config(), a.demo)
        if a.json:
            print(json.dumps(snap, ensure_ascii=False, indent=2))
        else:
            if a.watch and couleur:
                print("\033[2J\033[H", end="")
            afficher(snap, couleur)
        if not a.watch:
            return 0
        time.sleep(a.watch)


if __name__ == "__main__":
    sys.exit(main())
