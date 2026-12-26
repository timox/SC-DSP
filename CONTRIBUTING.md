# Proposer un effet à SC-DSP

Le dépôt conserve les effets dans un seul [catalog.json](catalog.json). Chaque objet de `effects` contient la formule SuperCollider, les réglages, l’aide et la provenance. Une contribution passe par une branche et une pull request. Plusieurs personnes peuvent proposer des effets dans le même dépôt. Les logiciels lisent une copie embarquée, sans synchronisation en ligne.

## Essayer les effets disponibles

Utilisez une compilation incluant [SCMixer #108](https://github.com/timox/SCMixer/pull/108). Cherchez **SC-DSP** dans **Dictionnaire DSP**. Pour écouter un effet, ouvrez **Traitements → Couloirs → Bibliothèque**, insérez **Sleet Bitcrush** et faites varier `crush` à faible volume. Comparez avec le contournement et ouvrez **Fiche DSP**. Sauvegardez puis rouvrez la session pour vérifier la valeur.

Pour tester une expression simple sans changer le catalogue, ouvrez un filtre LPF de source, puis **Fiche DSP → Variantes → Créer une variante pour modifier**. Ajoutez la variable `trimDb`, minimum −60, maximum 0, défaut −6. Remplacez la formule de la copie par `dry * trimDb.dbamp`. Vérifiez, enregistrez puis appliquez la copie à la source. À −6 dB, le niveau baisse d’environ moitié en amplitude. Revenez au modèle initial après l’essai. La copie remplace la formule du filtre. Elle reste locale et la grammaire des variantes limite les opérations utilisables.

## Déposer un nouvel effet

1. Créez un fork si vous n’avez pas accès en écriture. Dans votre clone de SC-DSP, créez une branche avec `git switch -c effects/mon-effet`.
2. Ajoutez un objet au tableau `effects`. Inspirez-vous de `sleet.dc` ou de l’[exemple de test](tests/test_structure.py). Choisissez un identifiant unique et générez un UUID v4 avec `python -c "import uuid; print(uuid.uuid4())"`. Conservez ces identifiants pour les révisions. Indiquez la véritable source, l’auteur, la licence, la description et une aide par réglage. Écrivez les décimales avec un point (`0.5`), jamais avec une virgule. Mettez à jour la version du catalogue.
3. Écrivez uniquement le calcul sur `input`, par exemple `input * trimDb.dbamp`. Les hôtes fournissent les bus et l’enveloppe SynthDef. Gardez le nombre de canaux. Déclarez de 1 à 16 paramètres dans un ordre stable, avec bornes finies, valeur initiale et unité.
4. Lancez `python test_catalog.py` et `python tests/test_structure.py`. Ces contrôles statiques vérifient les données et la génération des deux copies. Après relecture du code, lancez `python test_catalog.py --sclang sclang` pour compiler en mono, stéréo et trois canaux. Un fichier SuperCollider peut exécuter des commandes.
5. Commitez le changement de `catalog.json`, poussez la branche et ouvrez une PR vers `timox/SC-DSP`. Indiquez les dépendances, les essais, le niveau de sortie attendu et les limites connues.

## Vérifier les deux intégrations

Travaillez avec trois clones voisins, sur des branches de test. Depuis SC-DSP, lancez

```sh
python sync.py --mixer ../SCMixer --vst ../SC-VST
python sync.py --check --mixer ../SCMixer --vst ../SC-VST
```

**Attention au démarrage de SCMixer.** Dans la [révision testée](https://github.com/timox/SCMixer/blob/accc399199fb992774ffa1531f8559d0a98fc34e/engine/src/contract/sc-dsp.js), chaque identifiant doit avoir sa correspondance dans `effectFunctions`. Si elle manque, le moteur s’arrête au chargement du catalogue. Ne remplacez pas le JSON d’une installation en service.

Pour l’exemple de gain, la correspondance est

```js
case 'trial.trim':
  return [fn('AbstractFunction.dbamp', direct('this', 'trimDb'))];
```

Vérifiez aussi les signatures dans `dsp-calls.js` et la grammaire de `variant-formula.js`. Régénérez les données Qt avec `node engine/tools/export-fixtures.mjs` depuis SCMixer. Dans les révisions testées, les tests de nombre d’effets de `engine/tests/sc-dsp.test.js`, `desktop/tests/sc-dsp.test.mjs` et [ScDspTest.cpp](https://github.com/timox/SC-VST/blob/558fc6daa19942d847f3fa504737288af1bbba06/test/ScDspTest.cpp) attendent dix entrées. Actualisez le compte attendu et ajoutez un cas qui contrôle la nouvelle fiche.

Lancez les tests des deux applications, puis [comparez les rendus](README.md#compare-the-two-audio-paths). Joignez les PR des deux hôtes à celle du catalogue. Pour distribuer la mise à jour, les deux applications doivent embarquer la nouvelle copie. Un changement du JSON sur GitHub seul ne modifie aucune installation.
