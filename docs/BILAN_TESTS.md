# BILAN DES TESTS VIDÉO
## Industrial Safety Monitor — Détection et suivi des casques

### 1. Objectif des tests

L'objectif est de vérifier le fonctionnement du système Industrial Safety Monitor sur huit vidéos de test.

Les tests permettent d'évaluer :
- La détection des travailleurs.
- Le suivi des identifiants.
- Le comptage des travailleurs uniques dans chaque vidéo.
- L'identification des situations de non-conformité.
- La génération des vidéos annotées.
- L'enregistrement des événements dans les fichiers CSV.

Les résultats ont été vérifiés par inspection des vidéos annotées.

### 2. Résultats globaux

| Vidéo | Images traitées | Travailleurs uniques | Travailleurs non conformes | Événements CSV |
|---|---:|---:|---:|---:|
| VID_1 | 484 | 4 | 0 | 0 |
| VID_2 | 585 | 4 | 1 | 1 |
| VID_3 | 489 | 5 | 4 | 6 |
| VID_4 | 307 | 11 | 10 | 11 |
| VID_5 | 382 | 4 | 3 | 3 |
| VID_6 | 522 | 5 | 0 | 0 |
| VID_7 | 408 | 4 | 0 | 0 |
| VID_8 | 554 | 5 | 5 | 6 |
| **TOTAL** | **3 731** | **42** | **23** | **27** |

**Remarque :** les totaux de travailleurs uniques et de travailleurs non conformes sont des sommes calculées vidéo par vidéo. Ils ne représentent pas nécessairement des personnes différentes sur l'ensemble des huit vidéos.

### 3. Analyse par vidéo

#### VID_1
- Images traitées : 484.
- Travailleurs uniques : 4.
- Travailleurs non conformes : 0.
- Événements CSV : 0.
- Résultat : aucun événement de non-conformité enregistré.

#### VID_2
- Images traitées : 585.
- Travailleurs uniques : 4.
- Travailleurs non conformes : 1.
- Événements CSV : 1.
- Résultat : une situation de non-conformité identifiée.

#### VID_3
- Images traitées : 489.
- Travailleurs uniques : 5.
- Travailleurs non conformes : 4.
- Événements CSV : 6.
- Résultat : plusieurs événements enregistrés pour différents identifiants.

#### VID_4
- Images traitées : 307.
- Travailleurs uniques : 11.
- Travailleurs non conformes : 10.
- Événements CSV : 11.
- Résultat : plusieurs situations de non-conformité détectées pendant la séquence.

#### VID_5
- Images traitées : 382.
- Travailleurs uniques : 4.
- Travailleurs non conformes : 3.
- Événements CSV : 3.
- Résultat : trois travailleurs signalés.

#### VID_6
- Images traitées : 522.
- Travailleurs uniques : 5.
- Travailleurs non conformes : 0.
- Événements CSV : 0.
- Résultat : aucun événement de non-conformité enregistré.

#### VID_7
- Images traitées : 408.
- Travailleurs uniques : 4.
- Travailleurs non conformes : 0.
- Événements CSV : 0.
- Résultat : aucun événement de non-conformité enregistré.

#### VID_8
- Images traitées : 554.
- Travailleurs uniques : 5.
- Travailleurs non conformes : 5.
- Événements CSV : 6.
- Résultat : cinq travailleurs signalés, avec six événements enregistrés.

### 4. Fichiers produits

Pour chaque vidéo, le système génère :

- Une vidéo annotée dans `results/videos/`.
- Un fichier CSV dans `results/csv/`.

Les captures d'écran utilisées pour illustrer les résultats sont disponibles dans `results/screenshots/`.

### 5. Vérification des résultats

Les huit vidéos traitées ont été examinées visuellement.

Les fichiers CSV permettent de retrouver les événements enregistrés et leurs informations, notamment :
- L'identifiant du travailleur.
- L'horodatage vidéo.
- Le temps en secondes.
- L'événement.
- Le statut.

### 6. Conclusion

Les tests réalisés sur les huit vidéos montrent que le système peut détecter et suivre les travailleurs, compter les identifiants uniques dans chaque séquence et enregistrer les situations de non-conformité.

Au total, 3 731 images ont été traitées et 27 événements ont été enregistrés dans les fichiers CSV.

Ces résultats constituent le bilan expérimental du projet Industrial Safety Monitor.