# LumenTech · frontend (maquette PoC)

Prototype React cliquable de la plateforme LumenTech : « Le juste prix, dans votre langue. »
Toutes les données sont **factices** (bandeau « Données de démonstration » sur chaque écran).

## Lancer

```bash
npm install
npm run dev      # http://localhost:5173
npm run build    # vérifie les types puis construit dist/
npm run lint
```

## Écrans (cahier des charges, section 5)

| Réf. | Écran | Route |
|---|---|---|
| P-01 | Accueil | `/` |
| P-02 | Choix du lieu | `/lieu?produit=mais` |
| P-03 | Page d'une zone | `/zone/departement/plateau`, `/zone/commune/ketou` |
| P-04 | Fiche d'un marché | `/marche/ketou-central` |
| P-05 | Fiche prix | `/prix/mais/ketou-central` |
| P-06 | Comparer | `/comparer` |
| P-07 | Tendance | `/tendances` |
| P-08 | Recherche | `/recherche?q=ketou` |
| P-09 | Aucune donnée | `/prix/soja/ikpinle` (affichée dès qu'il n'y a pas de relevé) |
| — | Tous les prix / Marchés | `/prix`, `/marches` |
| C-01 à C-05 | Sources, Comment lire, À propos, Contact, Confidentialité | `/sources`, `/comment-lire`, `/a-propos`, `/contact`, `/confidentialite` |
| C-06 | Erreur / hors ligne | toute route inconnue |
| D-01 à D-03 | Coque du tableau de bord génératif | `/analyses` |

## Organisation

- `src/data/mock.ts` : référentiels et relevés factices (2 produits, 2 départements, 6 communes, 8 marchés).
  Cas de test : relevé récent, prudence (Adjarra), ancien (soja à Pobè), marché sans donnée (Ikpinlè),
  commune dont un seul marché a un relevé (Ifangni). La date du jour est figée à `DEMO_TODAY`.
- `src/data/helpers.ts` : fraîcheur, conversions d'unités, synthèses de zone (jamais de mélange de produits
  ni de types de prix), recherche tolérante aux accents et aux fautes.
- `src/i18n/` : textes de l'interface en `fr.ts` et `yo.ts` (le yoruba est un **brouillon à faire relire**).
  Ajouter le fon = ajouter un fichier `fon.ts`.
- `src/components/` : mise en page, cartes de prix, boutons Écouter / WhatsApp, courbe SVG.
- `src/pages/` : un fichier par écran.

## Règles respectées

- Chaque prix affiche source, date, lieu, unité et type ; sans relevé, l'écran le dit (aucun prix estimé).
- Badge de fraîcheur : couleur + mot (seuils provisoires : < 7 j, 7–15 j, > 15 j).
- Police Nunito Sans hébergée localement, texte ≥ 16 px, boutons ≥ 48 px, utilisable dès 360 px.
- « Écouter » utilise la synthèse vocale du navigateur (audio de test ; pas de voix yoruba disponible).
