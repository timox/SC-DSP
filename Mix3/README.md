# Mix 3

Ouvre Ecoute.html dans un navigateur récent, charge un morceau, lance la lecture puis clique sur « Cloche · 1 kHz ». La page contient les cinq DSP compilés en WebAssembly et traite le fichier localement. Si le navigateur bloque le traitement audio des fichiers locaux, lance `python3 -m http.server 8000 --bind 127.0.0.1` dans le dossier décompressé puis ouvre http://127.0.0.1:8000/Ecoute.html.

Chaque fichier .dsp est autonome avec la bibliothèque standard Faust. Ouvre-le dans https://faustide.grame.fr/ ou compile-le avec Faust 2.95.5. Deux entrées et deux sorties. Fréquences testées de 44,1 à 96 kHz. Aucune compensation de latence nécessaire. Les isolateurs modifient la phase même à gain neutre, attention en traitement parallèle.

## Réglages

- Grave, médium et aigu précèdent les filtres. Les valeurs sont en dB. Sur les isolateurs master, −60 coupe complètement la branche. Les bandes adjacentes se recouvrent.
- HP à 15 Hz et LP à 20 000 Hz désactivent les filtres. Chaque filtre actif est un Butterworth du second ordre, 12 dB/octave. Ces deux commandes sont des ajouts communs aux cinq profils.
- Pour déplacer la cloche, multiplie les deux fréquences par le même facteur. Pour la resserrer, rapproche les coupures. Le sommet baisse aussi. Le passe-bande atténue les extrêmes. Pour amplifier le centre, monte le médium.
- À 48 kHz, avec HP 700 Hz et LP 1 400 Hz, EQ et sortie à 0 dB, le maximum mesuré est de −1,93 dB à 990 Hz. On mesure −33,82 dB à 100 Hz et −36,87 dB à 10 kHz.
- La démo réserve 6 dB de marge et réinitialise les réglages au changement de profil ou de préréglage. Le graphique indique le gain du traitement, sortie incluse. Le bouton original conserve ce gain de sortie. Les sources Faust démarrent à 0 dB de sortie. Aucun limiteur.

## Choix de modélisation

- [Ecler WARM4](https://www.eclerdj.com/products/warm4) — WarmChannel utilise des séparations Linkwitz-Riley d’ordre 2 à 200 Hz et 6,8 kHz, avec +10 dB et des minima de −30/−25/−30 dB. WarmMaster utilise l’ordre 4 à 300 Hz et 4 kHz avec +12 dB. La coupure totale du master est idéalisée.
- [Union Audio orbit.4 LE, manuel p. 14](https://cdn.shopify.com/s/files/1/0622/0657/4730/files/Orbit_LE_User_Guide_Issue_1.pdf?v=1725434413) — OrbitManual reprend 200 Hz et 2 kHz comme points de séparation. Le manuel indique −3 dB et un médium à 800 Hz. Le modèle simplifié LR2 donne −6 dB aux séparations et un médium vers 630 Hz. OrbitWeb reprend 110 Hz et 3 kHz dans le descriptif de la [fiche produit](https://www.unionaudio.co.uk/products/orbit-4-le). Les deux proposent +6 dB.
- CR1604 est une interprétation studio libre inspirée de Mackie. Deux plateaux à 80 Hz et 12 kHz entourent une cloche à 2,5 kHz, Q de 1 et plage de ±15 dB. Paramètres choisis sans vérification sur la console originale.

Ces modèles linéaires couvrent l’égalisation uniquement. Ils ne modélisent ni saturation analogique, ni synthèse subharmonique, ni sommation de console.

## Dans SCMixer et le portable

Le catalogue (version 1.4.1) reprend les cinq profils sous les identifiants `scmixer.mixwarmchannel`, `scmixer.mixwarmmaster`, `scmixer.mixorbitmanual`, `scmixer.mixorbitweb` et `scmixer.mixcr1604`. Ils deviennent des traitements de couloir dans SCMixer et passent, comme les autres entrées, par FaustCollision pour un module autonome. Les réglages gardent les plages des sources Faust : `bassDb`, `midDb`, `trebleDb`, `hpHz`, `lpHz` et `levelDb`, ce dernier pour la sortie.

Les expressions utilisent les filtres B de SuperCollider (formules RBJ, transformation bilinéaire avec préaccentuation). Les filtres SVF de Faust donnent la même fonction de transfert pour ces réglages. À 48 kHz, sur 210 points (sept fréquences, six réglages, cinq profils), l’écart maximal mesuré entre le rendu NRT et le Faust compilé est de 0,043 dB. `python3 tests/mix3_render.py` vérifie 22 de ces points à 0,15 dB près.

Différences avec les fichiers Faust :

- **Lissage** : comme Faust, les gains, les fréquences (en logarithme) et les fondus de contournement suivent un lissage du premier ordre de 12 ms de constante de temps : `LagUD.kr(…, 0.0828931, 0.0828931)`, soit 12 ms × ln(1000). Il tourne à la cadence de contrôle, une fois par bloc : les filtres gardent ainsi leurs coefficients de bloc au lieu de les recalculer à chaque échantillon. Après un saut de réglage, l’enveloppe suit celle de Faust à 0,1 dB près pour les gains et le niveau, et à 0,7 dB près pendant un balayage rapide du passe-haut.
- **Positions extrêmes** : à HP 15 Hz ou LP 20 000 Hz, le filtre est contourné par un fondu immédiat au lieu d’un fondu de 12 ms. Le fondu porte sur le dernier hertz de la course.
- **Fréquence maximale** : Faust borne les fréquences à 0,45 fois la fréquence d’échantillonnage. Le catalogue ne connaît pas cette fréquence : à 44,1 kHz, un passe-bas réglé entre 19 845 et 20 000 Hz reste à sa valeur.
- **Coupure des branches** : à −60 dB, la branche est coupée. Le passage se fait sur le dernier dixième de décibel.
- **Coût** : sans élimination des sous-expressions communes, une expression du catalogue duplique les filtres d’entrée, soit 18 filtres du second ordre par canal pour un profil LR2 (Faust : 8). Le portable passe par Faust, qui élimine ces doublons.

### WarmChannel

Grave sous 200 Hz, médium jusqu’à 6,8 kHz, aigu au-dessus. Séparation LR2 avec branche haute inversée et phase du grave alignée sur 6,8 kHz. Minima −30, −25 et −30 dB, sans coupure totale.

### WarmMaster

Séparation LR4 à 300 Hz et 4 kHz. Le grave passe par un passe-tout du second ordre à 4 kHz (Q 0,707), comme `fi.crossover3LR4`. −60 dB coupe la branche.

### OrbitManual et OrbitWeb

Même structure que WarmChannel, avec des séparations à 200 Hz et 2 kHz (OrbitManual) ou 110 Hz et 3 kHz (OrbitWeb). +6 dB au maximum, −60 dB coupe la branche.

### CR1604

Plateau grave à 80 Hz (pente 1, soit Q 0,707), cloche à 2,5 kHz de Q 1, plateau aigu à 12 kHz. ±15 dB.

## Crédits

Les modules WebAssembly intégrés à Ecoute.html proviennent des cinq sources Faust de ce dossier. Ils utilisent les filtres SVF d’Oleg Nesterov (© 2020) et les séparateurs LR4 de Dario Sanfilippo (© 2022), sous [licence STK 4.3](../STK-4.3.0.md), ainsi que maths.lib de GRAME (LGPL 2.1 ou ultérieure avec exception Faust).
