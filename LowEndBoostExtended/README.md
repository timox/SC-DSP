# LowEnd Boost Extended

Identité distincte `faust.lowendboostextended`, deux entrées et deux sorties stéréo.

| Réglage | Domaine | Initial |
|---|---|---|
| Frequency | 20–500 Hz | 80 Hz |
| Boost | 0–36 dB | 6 dB |
| Focus | Q 0.5–4 | 1.4 |

Le filtre en cloche utilise la primitive officielle `fi.svf.bell(freq,q,gain)` de Faust (`filters.lib`, gain exprimé en dB), exactement comme le filtre source du LowEnd Boost historique de [SCMixer c09782b](https://github.com/timox/SCMixer/commit/c09782b82336d3a55439cf3da9f3d4cae9ec289d). La nouvelle identité conserve les valeurs initiales et la fonction de filtrage, sans le détecteur de crête ni la réduction automatique du renfort. Chaque voie est indépendante ; pas de normalisation, de limiteur, de compensation de gain ou d'écrêtage. Les paramètres sont lissés par `si.smoo` ; les minima de Frequency et Focus gardent les paramètres du filtre positifs durant l'initialisation du lissage.

Les domaines sont ceux du modèle Extended, pas un plafond de signal. À 0 dB le filtre est neutre ; les crêtes flottantes peuvent dépasser 1. Le descripteur est extrait du JSON Faust, pas calculé par une autre implémentation du filtre.

Le test hors ligne commun de la famille LowEnd compile la classe Faust réelle. Le cas Extended vérifie aux trois taux 44,1/48/96 kHz : +12 dB avec un signal fort sur l'autre voie, neutralité à 0 dB, +36 dB à 20, 80 et 500 Hz aux deux extrêmes de Q, et automation indépendante du découpage de blocs. Voir `python3 tests/lowend_boost.py`. Pas de qualification VST3 ou de publication revendiquée par ce dépôt.
