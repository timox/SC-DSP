# Low End

Un seul DSP stéréo Faust, six profils de comportement. Aucun modèle neuronal
embarqué, aucun moteur supplémentaire. Ce processeur ne réalise pas une
séparation de sources kick/basse : il évalue la variation temporelle de
l'enveloppe de la bande grave. Deux sons simultanés peuvent influencer le même
détecteur.

## Loi 1

- Crossover Linkwitz–Riley 4 (24 dB/octave) fourni par la bibliothèque Faust.
  Le signal aigu n'est pas multiplié par le gain dynamique, mais le crossover
  introduit une rotation de phase et n'a pas une séparation idéale.
- Détecteurs rapide et lent sur le maximum des amplitudes absolues des deux
  canaux. L'écart entre leurs niveaux en dB donne un indicateur d'attaque
  borné entre 0 et 1. Le détecteur rapide est fixé à 2/35 ms; le lent est
  configurable. Le gain commun préserve les différences de niveau stéréo.
- Le gain de la bande grave est la somme en dB d'un terme Punch pondéré par
  l'indicateur d'attaque, d'un terme Sustain pondéré par son complément et
  d'une réduction de compression déterminée par le seuil et le ratio, sans
  plafond fixe de réduction. Lissage du gain à 3 ms. Punch et Sustain :
  −36 à +36 dB ; seuil : −72 à 0 dB ; ratio : 1:1 à 100:1.
  Les plages temporelles et la fréquence de coupure sont inchangées.
- Mix interpole en amplitude entre le grave filtré et le grave traité. Le
  signal de référence à Mix=0 est le crossover recombiné, pas l'entrée
  non filtrée; un bypass hôte doit être traité séparément.
- Pas de limiteur, pas de protection true peak, pas de saturation analogique.
  Warm Low End désigne uniquement une réponse de gain plus douce. Le signal
  flottant de sortie peut dépasser 1 (0 dBFS) : aucun écrêtage, limiteur,
  gain de compensation ou protection automatique ne doit le modifier. Le
  niveau de sortie est du ressort de l'utilisateur ; un voyant de clip de
  l'hôte est informatif uniquement.

## Profils

`profiles.json` est une banque de paramètres sur le même DSP; chaque profil
peut être édité en conservant la même loi. Les cibles sont des choix de conception,
et non des valeurs déduites d'un corpus musical. Les réglages de fréquence,
d'attaque et de relâchement sont fixés avant la recherche; Punch, Sustain,
Threshold et Ratio sont sélectionnés par minimisation de l'erreur quadratique
sur trois fenêtres temporelles d'un signal synthétique à 55 Hz. Les valeurs
mesurées sont relatives au même crossover neutre. Le script rend chaque
candidat avec le vrai DSP compilé; il ne simule pas la loi en Python et ne
recompile pas pour chaque profil.

`measurements.json` contient les résultats de validation à 44,1, 48 et 96 kHz
avec un signal indépendant à 73 Hz, le résidu de modification à 2 kHz et les
tests de silence, invariance du découpage de blocs et symétrie stéréo.
Le test de régression vérifie également les mesures à 73 Hz, le rapport
stéréo non unitaire et un changement de profil à un échantillon précis
sans réinitialiser le DSP, pour deux tailles de blocs. Le même banc vérifie les extrêmes aux trois fréquences : Sustain ±36 dB,
contraste Punch, ratio 100:1 et seuil −72 dB au-delà de l'ancien plafond,
Mix=0, partitions et conservation de l'image stéréo, y compris des crêtes
flottantes au-dessus de 1. Ce test ne constitue
pas une mesure psychoacoustique de l'absence de clic ni un test d'hôte VST3.

Prérequis de test : Faust, compilateur C++17, en-têtes Faust et NumPy.
Depuis la racine du dépôt :

```sh
python3 tests/lowend_profiles.py
python3 tests/lowend_profiles.py --fit
```

Variables optionnelles : FAUST, FAUST_LIBS, FAUST_INCLUDE, CXX.
Mesures de référence effectuées avec Faust 2.79.3 en simple précision sous Linux.

## Métadonnées de l’atelier

`descriptor.json` est une projection du JSON UI émis par Faust lors de la
compilation du test, sans recopie des réglages. Le test ordinaire contrôle son
identité, ses ports, ses huit clés, les adresses et limites physiques; il est
régénérable avec `python3 tests/lowend_profiles.py --descriptor`.
La synchronisation existante `sync.py --mixer <SCMixer>` produit aussi
`engine/src/contract/faust-dsp.json` : source exacte et empreinte, descripteur,
banque de profils. Aucun code SuperCollider n'est produit pour cet effet
natif; le C++ historique de SC-VST reste inchangé.

## Raccordement à SCMixer

Source Faust autonome, non ajoutée au catalogue historique des expressions
SuperCollider. Le générateur existant doit prendre ce fichier en charge une
seule fois pour un modèle VST3 ou standalone. Les identifiants Faust alphanumériques de la banque (`crossover`, `punch`,
`sustain`, `threshold`, `ratio`, `detectorAttack`, `detectorRelease`, `mix`)
servent de clés de raccordement; les libellés affichés restent indépendants. Pas de copie du DSP ni de
compilation par profil. Le sélecteur de profil charge les valeurs dans les
paramètres existants; les knobs, faders et graphes de l'atelier peuvent être
raccordés aux mêmes paramètres. Le raccordement au générateur/atelier, les
tests d'automatisation en hôte et l'écoute musicale restent à faire.
