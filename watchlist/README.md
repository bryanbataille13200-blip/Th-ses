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

## Watchlist actuelle (zones calées sur les thèses le 14/12/2026)

| Secteur | Société | Zone d'achat | Zone forte | Source des zones |
|---|---|---|---|---|
| Santé | Intuitive Surgical (ISRG) | 359–400 $ | 315–359 $ | Thèse v1 (24/11) : cibles 12 % / 15 %/an |
| Santé | Revvity (RVTY) | 128–135 $ | 118–128 $ | Thèse du 22/11 (repli 130-135 $) + cibles déduites de l'espérance |
| Streaming | Netflix (NFLX) | 60–66 $ | 52–60 $ | Note T3 (20/10) : cible 15 %/an 66 $, renfort sous 60 $ |
| Paiements | Mastercard (MA) | 560–610 $ | 490–560 $ | Pas de thèse |
| Paiements | Visa (V) | 360–395 $ | 310–360 $ | Pas de thèse |
| Paiements | Adyen (ADYEN.AS) | 770–860 € | 645–770 € | Thèse v1 (12/12) : entrée < 860 €, renfort < 770 € |
| Paiements | Klarna (KLAR) | 14,4–16,9 $ | 11–14,4 $ | Thèse v1.3 (14/12) : prix juste à 15 %/an 14,4 $ prudent / 16,9 $ central, renfort < 12 $ |
| Luxe | Hermès (RMS.PA) | 900–1 000 € | 805–900 € | Thèse v1 (19/12) : première ligne < 1 000 €, renfort < 900 € |

Le détail, avec le lien vers chaque thèse, est dans le champ `these` / `source` de `watchlist.json` et dans les fiches du rapport.

Source des cours : Yahoo Finance (gratuit, en léger différé). Outil de suivi, pas un conseil en investissement.
