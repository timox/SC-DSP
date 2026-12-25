# Bibliothèque complémentaire • version 1.3

Calculs originaux sous GPL-3.0, écrits avec les seuls UGens du cœur de SuperCollider 3.13. Aucun sc3-plugins, aucun tampon externe. Chaque fiche liste les fonctions appelées et l’origine de chaque argument : réglage, valeur calculée, valeur fixe ou valeur par défaut de SuperCollider. Elle sépare les contraintes imposées par SuperCollider des choix propres au DSP.

## Règles communes

- **Contrat du catalogue** • Une seule formule sur `input`, pour 1 à 16 canaux, sans variable locale ni indice de canal. Un traitement stéréo propre à gauche ou à droite n’est donc pas exprimable. Chorus et Auto Pan décalent la phase de leur oscillateur selon le rang du canal, Stereo Width lit la moyenne des canaux. Les sept autres traitent chaque canal à l’identique.
- **Phase par canal** • `0.series(1, input.asArray.size - 1) * (6.28318531 / input.asArray.size)` donne 0, 2π/n, 4π/n… En stéréo 0 et π, en mono 0. `asArray` rend le calcul identique quand l’hôte fournit un canal seul.
- **Mélange** • `mix` est un fondu linéaire `input × (1 − mix) + traité × mix`. Il s’ajoute au fondu actif / contourné de l’hôte, qui reste maître du contournement.
- **Réglages** • Lus au débit de contrôle, sans lissage dans la formule. Les UGens modulés par une sinusoïde la reçoivent au débit audio, la grammaire SCMixer n’acceptant que `.ar`.
- **FaustCollision** • Chaque formule est traduite par [FaustCollision](https://github.com/vanderaalle/faustcollision) révision `df1fc95`, en mono et en stéréo, puis comparée à scsynth aux valeurs minimale, initiale et maximale de chaque réglage. Les écarts relevés figurent dans les limites de l’effet concerné.

## Delay

**Fonctions** • `CombL.ar(in: input, maxdelaytime: 2, delaytime: delaySec, decaytime: delaySec × −6.90775528 / ln(max(feedback, 0.000001)))`. `mul` et `add` gardent leurs valeurs par défaut, 1 et 0.

**Provenance** • CombL applique à chaque passage le gain 0.001^(delaytime / decaytime) : decaytime est la durée d’une chute de 60 dB. Avec −6.90775528 = ln(0.001), ce gain vaut exactement `feedback`. La sortie de CombL ne contient pas le signal direct, que `mix` réintroduit.

**Effet** • Répétitions espacées de `delaySec`, chacune multipliée par `feedback`. À `feedback` 0, un seul écho. En régime établi, les fréquences multiples de 1 / delaySec montent jusqu’à 1 / (1 − feedback) : +26 dB à 0.95.

**Contraintes SuperCollider** • `maxdelaytime` dimensionne le tampon à la construction. FaustCollision l’exige constant. Le logarithme de zéro est infini.

**Choix du DSP** • Tampon de 2 s, égal au maximum de `delaySec`. Plancher de `feedback` à 0.000001, soit −120 dB par passage, pour éviter ln(0). Ce plancher reprend le minimum fini du catalogue. Retour borné à 0.95. Interpolation linéaire, moins coûteuse que CombC.

**Limites** • Même retard sur tous les canaux : ni ping-pong, ni décalage gauche/droite. Pas de synchronisation au tempo, pas de filtre dans la boucle. Un changement de `delaySec` en cours de lecture glisse en hauteur. Avec un retard fractionnaire, l’interpolation linéaire atténue un peu les aigus. Le banc de FaustCollision relève une queue continue de 0.0025 une seconde après un échelon continu de 0.5 : ce sont les échos de l’échelon, présents aussi dans scsynth.

## Reverb

**Fonctions** • `FreeVerb.ar(in: input, mix: mix, room: room, damp: damp)`. Valeurs initiales 0.33, 0.5 et 0.5, celles de la classe FreeVerb.

**Effet** • Huit filtres en peigne à retour passe-bas puis quatre passe-tout, sur chaque canal. `mix` est le fondu interne de FreeVerb, `room` allonge la queue, `damp` amortit les aigus du retour.

**Contraintes SuperCollider** • FreeVerb borne ses trois réglages entre 0 et 1. Ses longueurs de retard sont fixées en échantillons, sans adaptation à la fréquence d’échantillonnage : à 96 kHz, la pièce paraît deux fois plus petite qu’à 48 kHz. FreeVerb2 exige exactement deux entrées. GVerb rend deux canaux par entrée, et FaustCollision exige des constantes pour `roomsize`, `spread` et `maxroomsize`.

**Choix du DSP** • FreeVerb mono sur chaque canal, seule variante qui conserve le nombre de canaux et accepte tous les réglages variables.

**Limites** • Pas de décorrélation : deux canaux identiques produisent deux queues identiques, au centre. FreeVerb2 décale de 23 échantillons les retards du canal droit. Ni pré-retard, ni durée en secondes.

## Chorus

**Fonctions** • `DelayC.ar(in: input, maxdelaytime: 0.05, delaytime: (baseMs + modulation) × 0.001)`. Modulation : `SinOsc.ar(freq: rateHz, phase: phase par canal, mul: depthMs)`, `add` 0 par défaut.

**Effet** • Une voix retardée entre baseMs − depthMs et baseMs + depthMs, mêlée au signal direct. En stéréo, les deux modulations sont en opposition. Avec `depthMs` 0, simple retard fixe : à `mix` 0.5, filtre en peigne.

**Contraintes SuperCollider** • `maxdelaytime` est fixé à la construction et doit rester constant pour FaustCollision.

**Choix du DSP** • Tampon de 50 ms, supérieur au retard maximal de 35 ms. Bornes de `baseMs` 5–30 ms et de `depthMs` 0–5 ms, ce qui garde un retard positif. Interpolation cubique, adaptée à un retard modulé en continu.

**Limites** • Une voix, sans retour : pas de flanger. Sinusoïde seule, sans synchronisation au tempo. En mono, aucune différence de phase.

## Phaser

**Fonctions** • Trois `BAllPass.ar(in, freq: F, rq: widthRq)` en série, puis fondu avec le signal direct. F = `(centerHz × 2^SinOsc.ar(rateHz, 0, depthOct)).clip(30, 15000)`. `mul` et `add` par défaut.

**Effet** • Chaque passe-tout du second ordre tourne la phase de 360°. Mêlés à parts égales, la sortie directe et la sortie déphasée s’annulent là où le retard de phase vaut 180°, 540° et 900° : trois creux autour de F. À `mix` 1, seule la phase change.

**Contraintes SuperCollider** • L’aide de BAllPass met en garde contre les fréquences proches de 0. Avec `freq` au débit audio et `rq` au débit de contrôle, SuperCollider lit la fréquence en début de bloc et interpole les coefficients sur le bloc.

**Choix du DSP** • Bornes de F à 30 Hz et 15 kHz, sous la moitié de 44.1 kHz avec une marge. Trois étages. Balayage exponentiel en octaves, comme le DJ VCF.

**Limites** • Pas de retour, donc pas de résonance réglable autour des creux. Le même balayage sur tous les canaux. Aux grandes excursions, F reste collée aux bornes pendant une partie du cycle.

## Auto Pan

**Fonctions** • `input × SinOsc.ar(freq: rateHz, phase: phase par canal + 1.57079633, mul: depth × 0.5, add: 1 − depth × 0.5)`.

**Effet** • Le gain de chaque canal oscille entre 1 − depth et 1. Le premier canal part du maximum, comme le Tremolo. En stéréo, les deux gains sont en opposition et leur somme reste constante : un son présent sur les deux canaux se déplace sans variation de niveau global.

**Contraintes SuperCollider** • Aucune propre à l’effet.

**Choix du DSP** • Loi linéaire de balance, sans compensation à puissance constante. Chaque canal reste à sa place : la formule n’envoie pas la gauche vers la droite. À trois canaux et plus, décalage d’un tiers de cycle, puis d’une fraction 1 / n.

**Limites** • En mono, l’effet se réduit à un trémolo. Pas de synchronisation au tempo. Au centre du mouvement, chaque canal est à −6 dB si `depth` vaut 1.

## Gate

**Fonctions** • `Amplitude.ar(in: input, attackTime: 0.001, releaseTime: 0.1)` suit la crête. `(crête − thresholdDb.dbamp).sign.max(0)` vaut 1 au-dessus du seuil et 0 sinon. `LagUD.ar(ouverture, lagTimeU: attackSec, lagTimeD: releaseSec)` lisse la transition. Gain final : `floorDb.dbamp + (1 − floorDb.dbamp) × ouverture lissée`.

**Effet** • Porte ouverte, gain 1. Porte fermée, gain `floorDb`. Les temps de LagUD sont des durées de convergence à 60 dB, d’allure exponentielle.

**Contraintes SuperCollider** • Amplitude et LagUD expriment leurs temps comme des convergences à 60 dB. Sans opérateur de comparaison dans le catalogue, le seuil passe par `sign`.

**Choix du DSP** • Détecteur aux temps fixes de 1 ms et 100 ms. 100 ms limite la chute du détecteur entre deux crêtes d’une basse : 7.5 dB par demi-période à 40 Hz. Plancher −120 dB, minimum fini du catalogue.

**Limites** • Ni hystérésis, ni maintien, ni filtre de détection. Un niveau proche du seuil, ou une basse à moins de 7.5 dB au-dessus, peut ouvrir et fermer la porte à répétition. Chaque canal a sa propre détection : en stéréo, l’image peut basculer quand un seul canal franchit le seuil.

## De-esser

**Fonctions** • Bande basse : `LPF.ar(LPF.ar(input, splitHz), splitHz)`. Bande haute : `HPF.ar(HPF.ar(input, splitHz), splitHz)`. Sortie : bande basse + `Compander.ar(in: bande haute, control: bande haute, thresh: thresholdDb.dbamp, slopeBelow: 1, slopeAbove: ratio.reciprocal, clampTime: attackSec, relaxTime: releaseSec)`.

**Provenance** • Deux Butterworth du second ordre en série forment un filtre de Linkwitz-Riley du quatrième ordre. Les deux bandes sont en phase et leur somme est un passe-tout : amplitude plate, phase tournée autour de `splitHz`. SCMixer emploie la même séparation dans `~mxLR4Bands`.

**Effet** • Au-dessus du seuil, la bande haute est comprimée selon `ratio`. Le grave et le médium ne passent pas par le compresseur.

**Contraintes SuperCollider** • Compander a un coude franc. Sans variable locale, la bande haute est écrite deux fois : quatre HPF et deux LPF par canal.

**Choix du DSP** • `slopeBelow` 1, aucune expansion sous le seuil. Compression de toute la bande haute, sans passe-bande de détection.

**Limites** • À `ratio` 1, la sortie n’est pas identique à l’entrée : seule l’amplitude est conservée. Détection par canal. Pas d’écoute de la bande détectée.

## Frequency Shifter

**Fonctions** • `FreqShift.ar(in: input, freq: shiftHz)`, puis fondu avec le signal direct. `phase` garde sa valeur par défaut, 0. `mul` 1, `add` 0.

**Effet** • Toutes les composantes se déplacent du même nombre de hertz. Les rapports harmoniques ne sont plus respectés : sonorités métalliques ou inharmoniques. Une valeur négative descend vers le grave.

**Contraintes SuperCollider** • Avec une phase constante ou de contrôle, scsynth ignore l’argument `phase` (FaustCollision, sc-findings 32). Il n’est donc pas proposé comme réglage. La branche directe de la transformée de Hilbert est un passe-tout, pas le signal d’entrée.

**Choix du DSP** • Décalage limité à ±2 000 Hz. Valeurs initiales 0 Hz et `mix` 1 : la sortie a l’amplitude de l’entrée.

**Limites** • À `mix` intermédiaire, le signal direct et la branche de Hilbert interfèrent, même sans décalage. Mesuré à 0 Hz et `mix` 0.5 : −0.7 dB à 50 Hz, −5.7 dB à 200 Hz, −0.6 dB à 1 kHz, −12.5 dB à 5 kHz, −1.9 dB à 15 kHz. Les composantes déplacées sous 0 Hz se replient.

## Resonz

**Fonctions** • `Resonz.ar(in: input, freq: hz, bwr: bwr) × levelDb.dbamp`. `mul` et `add` par défaut.

**Effet** • Passe-bande résonant de gain 1 à la fréquence centrale, avec des zéros au continu et à Nyquist. `bwr` est la largeur de bande divisée par la fréquence. Une bande étroite fait baisser le niveau global, d’où un gain jusqu’à +24 dB. RLPF et RHPF (GFX) et Band Pass existent déjà dans le catalogue.

**Contraintes SuperCollider** • L’aide de Resonz met en garde contre les fréquences proches de 0. La fréquence doit rester sous Nyquist.

**Choix du DSP** • Plage 20 Hz–20 kHz, comme les filtres GFX. `bwr` de 0.01 à 2.

**Limites** • FaustCollision calcule les coefficients en simple précision, scsynth en double. Au grave avec une bande étroite, l’écart de forme d’onde dépasse la tolérance de 2 % de FaustCollision : 2.6 % à 20 Hz et `bwr` 0.1, et des écarts du même ordre à 25, 30 et 50 Hz avec `bwr` 0.01. À 1 kHz, l’écart reste sous 0.02 %. Les crêtes peuvent dépasser le niveau d’entrée quand `levelDb` compense une bande étroite.

## Stereo Width

**Fonctions** • `input.asArray.mean + ((input − input.asArray.mean) × width)`.

**Effet** • Chaque canal est décomposé en moyenne des canaux (mid) et écart à cette moyenne (side). En stéréo, side vaut (G − D) / 2 à gauche et son opposé à droite. `width` multiplie l’écart : 0 donne du mono, 1 le signal inchangé, 2 des côtés doublés.

**Contraintes SuperCollider** • `mean` est une méthode de tableau. Un hôte peut fournir un canal seul sans tableau : `asArray` couvre ce cas.

**Choix du DSP** • Largeur de 0 à 2. Formule généralisée à n canaux par l’écart à la moyenne.

**Limites** • Sans effet en mono. Au-delà de 1, les crêtes et la sensibilité à la somme mono augmentent. Ni mono des basses, ni mesure de corrélation. Si l’hôte remplace certains canaux par du silence avant la formule, la moyenne les compte.

## Vérification

Sur un catalogue relu, avec sclang et scsynth dans PATH, lancer `python3 tests/bibliotheque_render.py`. Le rendu NRT utilise des sinus à −20 dB crête, 48 kHz, WAV 24 bits, sur un ou deux canaux. Chaque point compare le niveau RMS mesuré à un calcul. La tolérance est de 0.15 dB, comme pour les traitements DJ. Les annulations attendues acceptent toute valeur sous −60 dB. Deux exceptions : 0.6 dB pour la réduction du De-esser, où le suiveur de Compander ondule sur un sinus, et 0.5 dB pour le Resonz hors résonance, comparé au prototype analogique.

| Effet | Point de contrôle | Calcul |
| --- | --- | --- |
| Delay | Retard de 1 ms, demi-période à 500 Hz, `mix` 0.5 | Annulation |
| Chorus | Retard fixe de 5 ms, demi-période à 100 Hz, `mix` 0.5 | Annulation |
| Phaser | F = 1 kHz, `depthOct` 0, `mix` 0.5 | Retard de 540° à F, annulation |
| Auto Pan | Profondeur 1, un cycle entier dans la fenêtre | Chaque canal −4.26 dB, somme constante −6.02 dB |
| Gate | Seuil −10 dB, plancher −40 dB, sinus à −20 dB | −40 dB |
| De-esser | 10 kHz, séparation 6 kHz, `ratio` 20, seuil −30 et −40 dB | −7.7 et −14.4 dB |
| Resonz | 4 kHz pour un centre à 1 kHz, `bwr` 0.1 | −31.5 dB |
| Stereo Width | G et D opposés, largeur 0 | Annulation |

La compilation mono, stéréo et trois canaux se vérifie séparément avec `python3 test_catalog.py --sclang sclang`.
