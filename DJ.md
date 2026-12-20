# Traitements DJ • version 1.2

Calculs originaux sous GPL-3.0. Référence fonctionnelle [Allen & Heath Xone:92, AP5345](https://cdn.algam.net/pub/collections/documents_AE/ALLEN/Manuel%20Xone92.pdf), pages 22–28, 37 et 40. Aucun relevé sur console. Les mesures ci-dessous portent sur les formules numériques. Ni le bruit, ni la distorsion, ni la diaphonie, ni les lois des potentiomètres de la console ne sont modélisés.

## EQ

**DJ EQ 4** • 250, 350, 2 000, 2 500 Hz. Gain maximal +6 dB. Les deux cloches utilisent un Q réciproque interpolé de 1,6 à 0,6 entre −30 et +6 dB. Le manuel indique seulement le sens de cette variation. Sur les bandes externes, −30 est un repère de fin de course. Les six dernières unités mélangent le plateau à −24 dB et un filtre Butterworth à 12 dB/octave. Ce choix numérique peut entraîner des interactions de phase. La coupure ne met pas toute la voie en silence. Vérifier la marge avant de cumuler les gains.

## VCF

**DJ VCF** • Deux biquads de même fréquence et Q fournissent le grave et l’aigu. La bande est la différence entre le signal et leur somme. Les trois poids vont de 0 à 1. À 1/1/1 la reconstruction est directe, y compris en phase, contrairement à un véritable passe-tout déphaseur. À 0/0/0 la sortie est silencieuse. Les poids intermédiaires sont une extension du modèle. La résonance numérique 0,5–6 peut produire des crêtes. Elle ne représente pas les positions MILD et WILD, ni les cavaliers de limitation. Aucun écrêtage analogique.

**LFO intégré** • Sinusoïde libre en Hz, profondeur en octaves. La fréquence instantanée est bornée entre 30 Hz et 10 kHz pour ce modèle. AP5345 indique 20 kHz p. 7 et 10 kHz pour le passe-haut p. 26. Ce choix laisse de la marge à 44,1 et 48 kHz mais ne tranche pas la plage réelle. Les coefficients sont actualisés par bloc. Ni Tap, ni liaison de phase entre instances, ni pilotage par crossfader. Le balayage ne reproduit pas une forme d’onde mesurée.

## Cross

**DJ Crossfader** • Un gain par branche, X = (1 − position) puissance p, Y = position puissance p. Régler sideX sur 1 pour X et 0 pour Y. Le même contrôleur doit écrire les deux positions. La valeur de p varie de 0,66438562 à 0,033219281. Seul le creux de 4 dB au centre de la courbe progressive s’appuie sur la page 23. Le profil rapide est approximatif, sans zone morte. Deux sources corrélées peuvent dépasser le niveau nominal. Couper la branche avant de changer son côté.

## Monitor

**DJ Monitor** • Mélange linéaire en deux instances. Sur le bus casque seulement, sommer Cue × (1 − mix) et copie Master × mix avec le même listenMix. Sélectionner cueSide 1 et 0 respectivement. Aucun branchement implicite. L’hôte doit prélever la voie avant fader, gérer la sélection des voies et acheminer le casque. Pas de Split Cue, d’ampli casque ou de compensation automatique.

## Vérification

Sur un catalogue relu, avec sclang et scsynth dans PATH, lancer `python3 tests/dj_render.py`. Le rendu NRT utilise des sinus à −20 dB crête, 48 kHz, WAV 24 bits. Les 14 points de contrôle acceptent 0,15 dB d’écart aux calculs, avec un plancher d’affichage de −120 dB. Ce seuil est une tolérance de test logiciel. La compilation mono, stéréo et trois canaux se vérifie séparément avec `python3 test_catalog.py --sclang sclang`.

Pour calibrer, relever sur un exemplaire identifié les réponses en amplitude et phase à plusieurs positions, les combinaisons de filtres et la résonance avec cavaliers documentés. Mesurer chaque côté du fondu et le niveau casque séparément. Répéter à plusieurs niveaux avant d’attribuer une coloration au matériel.
