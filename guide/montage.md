# Guide de montage

## Le fichier projet
Les temps sont en secondes et suivent la vidéo de la personne : la voix reste donc synchronisée. La première scène commence à 0, chaque scène commence où la précédente finit. Les chemins partent du dossier du projet.

```json
{"video": "moi.mp4", "style": "studio-neon", "couleur": "#FFD62C", "sortie": "video-finale.mp4", "musique": true, "voix": true,
 "scenes": [
  {"type": "carte", "debut": 0, "fin": 2, "illustration": "stock.mp4", "petit": "Si ton colis", "grand": "PÈSE", "script": "plus de 20 kg"},
  {"type": "presentateur", "debut": 2, "fin": 4, "petit": "En plein", "neon": "Centre-ville"}]}
```

| Type | Usage | Textes possibles |
| --- | --- | --- |
| carte | Ouverture : une illustration qui rétrécit en carte | petit, grand, script |
| presentateur | La personne détourée, texte derrière la tête | petit, puis grand ou neon ; script ; legende |
| prix | Un chiffre en très grand | petit, grand, script |
| illustration | Image ou vidéo plein écran | legende |

Options : `gros_plan` (texte à gauche, personne à droite), `decor` (image floutée derrière la personne), `fixe` (illustration sans zoom), `fond` (trois couleurs du mur), `entree` (coupe, glisse, flou). Dans une légende, le mot entre astérisques passe en couleur : `On récupère tes *colis*`.
Sans illustration, `carte` et `illustration` gardent la personne à l'écran.

## Règles
1. Une scène dure 1 à 2,5 s. Couper sur un silence ou un début de phrase, jamais au milieu d'un mot.
2. `grand` et `neon` : 1 ou 2 mots. `legende` : 6 mots au plus. Écrire ce que la personne dit, sans rien inventer.
3. Commencer par une phrase qui accroche, finir par une action claire.
4. Un écran ou un document à l'image reste fixe : mettre `"fixe": true`.
5. Un objet tombe, se pose ou bouge comme dans la réalité. Pas de mouvement sans raison.
6. Prix, délais et remises : uniquement ceux donnés par l'utilisateur.

## Contrôles avant livraison
- Regarder l'aperçu : cheveux, mains et épaules propres, tête au même endroit, texte lisible, visage jamais couvert.
- Si le détourage est mauvais, choisir un autre passage ou demander une nouvelle prise. Ne pas le cacher.
- Vérifier la durée, le son et le poids (moins de 30 Mo).

## Conseils de tournage
Sans mode portrait ni flou d'arrière-plan. Mur uni d'une couleur différente des vêtements, lumière de face, espace au-dessus de la tête, deux mains dans le cadre, pièce calme.
