---
title: La méthode débutante
description: Résoudre le Rubik's Cube en sept étapes, avec sept petites séquences à retenir.
date: 2026-12-26
---

Un cube mélangé a l'air d'un chaos. Il se résout pourtant couche par couche, de bas en haut, sans jamais défaire ce qui est déjà en place. Cette méthode n'est pas la plus rapide, mais c'est la plus simple à comprendre, et presque tout ce qu'elle apprend resservira ensuite.

Chaque cube de cette page s'anime d'un clic : tu peux le faire tourner, avancer coup par coup et revenir en arrière. Les parties estompées ne comptent pas encore.

[TOC]

## Avant de commencer

### Trois sortes de pièces

Le cube n'est pas fait de 54 autocollants, mais de 26 pièces de trois sortes. On ne déplace jamais une couleur seule : on déplace une pièce, avec toutes ses couleurs.

```cube
setup:
mask: CENTERS_MASK
caption: 6 centres, une couleur chacun
```
```cube
setup:
mask: EDGES_MASK
caption: 12 arêtes, deux couleurs
```
```cube
setup:
mask: CORNERS_MASK
caption: 8 coins, trois couleurs
```

**Les centres ne bougent pas les uns par rapport aux autres.** Le blanc est toujours en face du jaune, le vert en face du bleu, le rouge en face de l'orange. C'est donc le centre qui donne la couleur d'une face, même quand tout le reste est mélangé.

Une pièce est à sa place quand chacune de ses couleurs touche le centre de la même couleur. L'arête blanche et verte, par exemple, n'a qu'un seul endroit où aller : entre le centre blanc et le centre vert.

### Lire les coups

Chaque lettre désigne une face, vue depuis tes mains, et lui fait faire un quart de tour dans le sens des aiguilles d'une montre, comme si tu regardais cette face de front.

| Coup | Face tournée | En anglais |
|---|---|---|
| `R` | droite | *right* |
| `L` | gauche | *left* |
| `U` | dessus | *up* |
| `D` | dessous | *down* |
| `F` | devant | *front* |
| `B` | derrière | *back* |

Sur les images, le devant est la face de gauche, et la droite celle de droite : c'est un cube tenu un peu de biais.

Une apostrophe inverse le sens : `R'` se lit « R prime ». Un 2 fait un demi-tour : `U2`. Enfin, un `y` minuscule ne tourne aucune face : c'est tout le cube qui pivote dans tes mains, dans le même sens que `U`.

```cube
setup:
moves: R
trails: R
caption: La face droite monte
```
```cube
setup:
moves: U
trails: U
caption: Le dessus part vers la gauche
```
```cube
setup:
moves: F
trails: F
caption: Le devant tourne à droite
```

## 1. La croix blanche

**Le but.** Placer les quatre arêtes blanches autour du centre blanc, chacune alignée avec le centre de son autre couleur.

Tiens le cube avec le blanc **en haut**. Cette étape se fait sans formule : cherche une arête blanche, amène-la sous sa place, puis fais-la monter. Trois situations reviennent sans cesse.

```cube
orientation: UF
mask: CROSS_TOP_MASK
setup: R2 D L F D F' B D2 B' L U' R2 D' R2 D F2 L2 D' R2 B2
moves: F2
caption: Blanc vers le bas : un demi-tour
```
```cube
orientation: UF
mask: CROSS_TOP_MASK
setup: D F' U' B2 U' B2 L2 U2 D R U L2 F2 U B2 L2 B2 U2 D'
moves: F'
caption: Dans la couronne du milieu : un quart de tour
```
```cube
orientation: UF
mask: CROSS_TOP_MASK
setup: L B R' F L2 F' U R L' D2 B' U2 D2 F' L2 F L2 U2 F'
moves: D R F' R'
caption: Blanc face à toi : on passe par le côté
```

Dans le dernier cas, faire `F2` placerait bien l'arête, mais à l'envers. Et le `R'` final n'est pas décoratif : il remet en place ce que `R` avait dérangé.

Voici une croix entière, depuis un vrai mélange. Six coups suffisent ici ; il en faudra davantage au début, et c'est normal.

```cube
orientation: UF
mask: CROSS_TOP_MASK
setup: L' B' L D B R F' R' L R B D' R' U L2 D R U
moves: F L B' D L2 U2
caption: Une croix complète
```

**L'erreur classique.** Faire une croix blanche sans regarder les côtés. Si l'arête blanche et rouge touche le centre vert, la croix est belle, mais fausse : la suite ne marchera pas.

## 2. Les coins blancs

**Le but.** Terminer la première couche en plaçant les quatre coins blancs.

Retourne le cube : **le blanc est maintenant en bas**, et il y restera jusqu'à la fin. Repère un coin blanc sur la couche du haut et lis ses deux autres couleurs : sa place est entre ces deux centres. Tourne le dessus pour l'amener juste au-dessus, puis tiens le cube pour que cette place soit devant à droite.

Il n'y a qu'une séquence à répéter, `R U R' U'`, jusqu'à ce que le coin soit rangé, blanc en bas.

```cube
mask: L1_MASK
setup: U2 R U' F2 R F L F' R F2 L2 R' U2 L U2
moves: R U R' U'
caption: Blanc à droite : une fois
```
```cube
mask: L1_MASK
setup: L U L' B2 R' F2 B' L' B D2 R B2 R' F2 D2 R' D2 R2
moves: R U R' U' R U R' U' R U R' U'
caption: Blanc dessus : trois fois
```
```cube
mask: L1_MASK
setup: R2 F' R2 F2 U2 B F2 U2 B' U F' U L F L' U2 F2
moves: R U R' U' R U R' U' R U R' U' R U R' U' R U R' U'
caption: Blanc devant : cinq fois
```

Un coin blanc est déjà en bas, mais au mauvais endroit ou mal tourné ? Place-le devant à droite et fais la séquence une fois : il remonte, et tu retrouves l'un des trois cas.

**L'erreur classique.** S'arrêter au milieu de la séquence parce que le coin semble arrivé. Va toujours au bout des quatre coups, `U'` compris, avant de regarder.

## 3. La deuxième couronne

**Le but.** Placer les quatre arêtes du milieu, celles qui n'ont **pas de jaune**.

Cherche sur la couche du haut une arête sans jaune. Tourne le dessus jusqu'à ce que sa couleur de devant touche le centre de la même couleur. Sa couleur du dessus dit alors de quel côté elle doit descendre.

```cube
mask: F2L_MASK
setup: R2 B2 L' B2 D2 R' F2 L2 U2 R' U' F2 U' F L F L2 D2
moves: U R U' R' U' F' U F
caption: Elle descend à droite
```
```cube
mask: F2L_MASK
setup: R2 U2 F2 R' F2 U2 B2 L B2 R' B L' U L2 U L2 B' R'
moves: U' L' U L U F U' F'
caption: Elle descend à gauche
```

Les deux séquences sont le miroir l'une de l'autre. Toutes deux commencent en éloignant l'arête de sa destination.

Il ne reste que des arêtes jaunes en haut, mais la couronne n'est pas finie ? Une arête est coincée au mauvais endroit, ou à l'envers. Fais la séquence une fois pour la sortir, puis replace-la normalement.

```cube
mask: F2L_MASK
setup: F2 U2 F U R U' R' U' F' R' F2 R U2 F2
moves: U R U' R' U' F' U F U2 U R U' R' U' F' U F
caption: Une arête à l'envers : on la sort, puis on la replace
```

**L'erreur classique.** Oublier d'aligner l'arête avec son centre avant de commencer. La séquence marche, mais elle range l'arête au mauvais endroit.

## 4. La croix jaune

**Le but.** Mettre du jaune sur le dessus des quatre arêtes du haut. Leurs côtés ne comptent pas encore, et les coins non plus.

Regarde seulement les arêtes du dessus : elles dessinent un trait, un angle ou rien du tout. La séquence est la même dans tous les cas, `F R U R' U' F'`.

```cube
mask: F2L_ELL_MASK
setup: F2 R2 D B2 D' R2 U F2 D' L2 B' U' R' U R B D
moves: F R U R' U' F'
caption: Un trait, tenu à l'horizontale : une fois
```
```cube
mask: F2L_ELL_MASK
setup: U' F B' R' F' U2 L' B2 L' F2 R2 D2 F2 L2 B'
moves: F R U R' U' F' F R U R' U' F'
caption: Un angle, tenu derrière à gauche : deux fois
```
```cube
mask: F2L_ELL_MASK
setup: U' L R' F L2 R B L' F' D2 L2 B' U2 B' R2 B
moves: F R U R' U' F' U2 F R U R' U' F' F R U R' U' F'
caption: Le centre seul : une fois, puis le cas de l'angle
```

**L'erreur classique.** Tenir le trait à la verticale, ou l'angle dans le mauvais coin. Rien n'est cassé, mais on tourne en rond : vérifie l'orientation avant chaque passage.

## 5. Les arêtes jaunes à leur place

**Le but.** Aligner les quatre arêtes de la croix jaune avec les centres des côtés.

Tourne le dessus : il y a toujours une position où deux arêtes au moins touchent leur centre. Si les quatre y sont, passe à la suite. Sinon, regarde si les deux bonnes sont voisines ou face à face.

```cube
mask: F2L_MASK | CROSS_TOP_MASK
setup: L' B2 L U F2 R' U R' D R2 U' F2 L2 U L2
moves: R U R' U R U2 R' U
caption: Voisines : tiens-les derrière et à droite
```
```cube
mask: F2L_MASK | CROSS_TOP_MASK
setup: L U L D L' U' L F2 D' L2 B2 D' R2 D B2 U'
moves: R U R' U R U2 R' U U' y' R U R' U R U2 R' U
caption: Face à face : une fois, puis on retrouve le cas des voisines
```

**L'erreur classique.** Oublier le dernier `U`. Sans lui, tout a l'air décalé d'un quart de tour.

## 6. Les coins jaunes à leur place

**Le but.** Amener chaque coin entre ses trois centres, **même s'il est mal tourné**. Un coin est à sa place dès qu'il porte les trois bonnes couleurs, quel que soit leur sens.

Cherche un coin déjà à sa place et tiens-le devant à droite : la séquence `U R U' L' U R' U' L` ne le touche pas et fait tourner les trois autres. Il faut la faire une ou deux fois.

```cube
setup: F R2 U2 B' R2 B R2 U2 F2 L F' R2 F L' F
moves: U R U' L' U R' U' L
caption: Un coin est à sa place : tiens-le devant à droite
```
```cube
setup: R B' L2 B R U' B' L2 B' R2 F2 D' F2 R2 B2 R2
moves: U R U' L' U R' U' L y U R U' L' U R' U' L
caption: Aucun : une fois, et il y en aura un
```

**L'erreur classique.** Croire qu'un coin est mal placé parce que son jaune n'est pas dessus. Compare ses trois couleurs, pas leur position.

## 7. Les coins jaunes dans le bon sens

**Le but.** Tourner les derniers coins sur eux-mêmes. Le cube est fini.

Tiens un coin mal tourné devant à droite et répète `R' D' R D` jusqu'à ce que son jaune soit dessus : **deux fois** si le jaune est à droite, **quatre fois** s'il est devant. Tourne ensuite **seulement le dessus** pour amener le prochain coin au même endroit, et recommence.

```cube
setup: F' L F2 R' F2 L' F' R F2 L' U2 L U2
moves: R' D' R D R' D' R D U R' D' R D R' D' R D R' D' R D R' D' R D U'
caption: Deux coins à tourner
```
```cube
setup: R' F' L F' L F' R F2 L2 B' U2 F B
moves: R' D' R D R' D' R D U R' D' R D R' D' R D U R' D' R D R' D' R D U2
caption: Trois coins à tourner
```

Pendant cette étape, le bas du cube se mélange. C'est prévu : il se remet en ordre tout seul avec le dernier coin.

**L'erreur classique.** Paniquer à la vue du mélange, ou pivoter tout le cube entre deux coins. Garde la même face devant toi du début à la fin, termine toujours les quatre coups, et ne tourne que le dessus entre deux coins.

## Et après ?

Refais-le sans regarder la page, une étape à la fois. Les séquences rentrent dans les doigts en quelques jours, bien avant d'entrer dans la tête.

Ensuite, le gain le plus net est de réunir les étapes 2 et 3 : placer chaque coin **avec** son arête, en un seul geste. C'est le cœur de la méthode CFOP, celle de la plupart des speedcubers.
