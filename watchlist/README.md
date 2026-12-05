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

Autres options : `--json` (sortie machine) et `--demo` (sans réseau, avec les cours de référence).

## Avec Claude Code

L'agent `.claude/agents/watchlist.md` gère la watchlist. Par exemple :

- « Ajoute ASML et Ferrari à ma watchlist » : il trouve le ticker et le secteur, recherche le cours, la fourchette 52 semaines et la valorisation, puis propose les zones.
- « Qu'est-ce qui est dans sa zone d'achat ? »
- « Retire Revvity » ou « Mets la zone d'achat de Visa à 380–400 ».

## Watchlist actuelle (cours de référence : clôture du 4 décembre 2026)

| Secteur | Société | Ticker | Cours réf. | Zone d'achat | Zone forte | Statut au 4/12 |
|---|---|---|---|---|---|---|
| Santé — Medtech & sciences de la vie | Intuitive Surgical | ISRG | 421,63 $ | 360–400 $ | 320–360 $ | Au-dessus (-5,1 %) |
| Santé — Medtech & sciences de la vie | Revvity | RVTY | 152,00 $ | 125–140 $ | 105–125 $ | Au-dessus (-7,9 %) |
| Communication — Streaming | Netflix | NFLX | 57,98 $ | 52–60 $ | 45–52 $ | **Zone d'achat** |
| Services financiers — Paiements | Mastercard | MA | 668,06 $ | 560–610 $ | 490–560 $ | Au-dessus (-8,7 %) |
| Services financiers — Paiements | Visa | V | 430,97 $ | 360–395 $ | 310–360 $ | Au-dessus (-8,3 %) |
| Consommation — Luxe | Hermès | RMS.PA | 1 301 € | 1 200–1 320 € | 1 050–1 200 € | **Zone d'achat** |

Le cours de Revvity est celui du 1er décembre 2026. La justification de chaque zone est dans le champ `these` de `watchlist.json` et dans le tableau de bord.

Source des cours : Yahoo Finance (gratuit, en léger différé). Outil de suivi, pas un conseil en investissement.
