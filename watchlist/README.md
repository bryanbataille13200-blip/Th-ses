# Watchlist : cours en direct et zones d'achat

Suivi des sociétés de la watchlist, regroupées par secteur, avec le cours en direct comparé à deux zones d'achat :

- **Zone d'achat** : niveau où le titre devient intéressant.
- **Zone forte** : niveau d'achat agressif, en général vers le plus bas 52 semaines.

Statuts possibles : *Zone forte*, *Zone d'achat*, *Proche* (à moins de 5 % de la zone d'achat), *Au-dessus*, *Sous la zone forte* (dans ce cas, vérifier que la thèse tient toujours).

## Utilisation

Il faut Python 3.9 ou plus récent, sans aucune dépendance à installer.

Tableau de bord web, rafraîchi toutes les 30 s, sur http://localhost:8765 :

```bash
python3 watchlist/watchlist.py --serve
```

Tableau dans le terminal, rafraîchi toutes les 60 s :

```bash
python3 watchlist/watchlist.py --watch 60
```

Autres options : `--json` (sortie machine), `--demo` (sans réseau, avec les cours de référence) et `--rapport fichier.html` (rapport de clôture autonome, voir ci-dessous).

## Rapport de clôture automatique

Chaque jour de bourse à 16 h 20, heure de New York (22 h 20 à Paris), une tâche planifiée Claude Code :

1. lance `python3 watchlist/watchlist.py --rapport watchlist/rapport-cloture.html` ;
2. republie l'artefact « Watchlist zones d'achat » avec les cours de clôture ;
3. envoie une notification push qui résume les alertes : changements de zone depuis la clôture précédente, et séances à ±3 % ou plus.

Le statut de la veille est recalculé à partir de l'historique de cours : il n'y a aucun état à conserver d'un jour à l'autre. Coût indicatif : environ 0,30 à 0,40 $ par exécution (une courte session).

Le rapport affiche les alertes, un graphique qui situe chaque titre par rapport à sa zone d'achat, puis une fiche par titre avec 6 mois de cours sur fond de zones.

## Avec Claude Code

L'agent `.claude/agents/watchlist.md` gère la watchlist. Par exemple :

- « Ajoute ASML et Ferrari à ma watchlist » : il trouve le ticker et le secteur, recherche le cours, la fourchette 52 semaines et la valorisation, puis propose les zones.
- « Qu'est-ce qui est dans sa zone d'achat ? »
- « Retire Revvity » ou « Mets la zone d'achat de Visa à 380–400 ».

## Watchlist actuelle (cours de référence : clôture du 4 décembre 2026)

| Secteur | Société | Ticker | Cours réf. | Zone d'achat | Zone forte | Statut au 4/12 |
|---|---|---|---|---|---|---|
| Santé — Medtech & sciences de la vie | Intuitive Surgical | ISRG | 421,63 $ | 360–400 $ | 320–360 $ | Au-dessus (-5,1 %) |
| Santé — Medtech & sciences de la vie | Revvity | RVTY | 157,53 $ | 125–140 $ | 105–125 $ | Au-dessus (-11,1 %) |
| Communication — Streaming | Netflix | NFLX | 57,98 $ | 52–60 $ | 45–52 $ | **Zone d'achat** |
| Services financiers — Paiements | Mastercard | MA | 668,06 $ | 560–610 $ | 490–560 $ | Au-dessus (-8,7 %) |
| Services financiers — Paiements | Visa | V | 430,97 $ | 360–395 $ | 310–360 $ | Au-dessus (-8,3 %) |
| Services financiers — Paiements | Adyen | ADYEN.AS | 805,60 € (11/12) | 760–840 € | 650–760 € | **Zone d'achat** |
| Services financiers — Paiements | Klarna | KLAR | 14,97 $ (11/12) | 12,5–14 $ | 10,5–12,5 $ | Au-dessus (-6,5 %) |
| Consommation — Luxe | Hermès | RMS.PA | 1 301 € | 1 200–1 320 € | 1 050–1 200 € | **Zone d'achat** |

La justification de chaque zone est dans le champ `these` de `watchlist.json` et dans le tableau de bord.

Source des cours : Yahoo Finance (gratuit, en léger différé). Outil de suivi, pas un conseil en investissement.
