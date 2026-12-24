# FICHE TECHNIQUE DU MODÈLE
## Industrial Safety Monitor — Détection des casques de chantier

### 1. Identification du modèle

| Élément | Description |
|---|---|
| Nom du projet | Industrial Safety Monitor |
| Architecture | YOLOv8n |
| Type de tâche | Détection d'objets |
| Framework | Ultralytics |
| Format du modèle | PyTorch (.pt) |
| Fichier utilisé | `models/best.pt` |
| Nombre de classes | 4 |
| Environnement | Python 3.11 |

Le modèle YOLOv8n est utilisé pour détecter les personnes et les têtes avec ou sans casque de sécurité dans les images vidéo.

### 2. Dataset

Le modèle repose sur un dataset consacré au port du casque de sécurité sur les chantiers.

Les données annotées sont organisées en deux ensembles :

| Ensemble | Nombre d'images |
|---|---:|
| Entraînement | 3 999 |
| Validation | 1 000 |
| Total | 4 999 |

Les annotations sont organisées au format YOLO et associées aux images correspondantes.

Le fichier de configuration du dataset est :

`dataset/data.yaml`

### 3. Classes de détection

Le modèle possède quatre classes :

| ID | Nom de classe | Description |
|---|---|---|
| 0 | head_with_helmet | Tête portant un casque |
| 1 | head | Tête sans casque |
| 2 | person_with_helmet | Personne portant un casque |
| 3 | person_no_helmet | Personne sans casque |

Cette organisation permet de combiner les informations relatives à la tête et à la personne pour analyser le port du casque.

### 4. Performances du modèle

Les métriques issues des résultats d'entraînement précédemment obtenus sont les suivantes :

| Métrique | Valeur |
|---|---:|
| Precision | 0.89341 |
| Recall | 0.79960 |
| mAP@50 | 0.87850 |
| mAP@50-95 | 0.59592 |

L'époque présentant le meilleur résultat enregistré est l'époque 20.

**Interprétation :**

- La précision mesure la proportion de détections positives correctes parmi les détections positives réalisées.
- Le rappel mesure la proportion d'objets réellement présents qui ont été détectés.
- mAP@50 mesure la performance moyenne de détection avec un seuil IoU de 0,50.
- mAP@50-95 évalue les performances sur plusieurs seuils IoU, de 0,50 à 0,95.

Ces valeurs correspondent aux résultats d'entraînement précédemment enregistrés. Elles ne constituent pas une nouvelle évaluation effectuée pendant la reconstruction du projet.

### 5. Intégration dans le système

Le modèle est chargé depuis le fichier :

`models/best.pt`

Il est utilisé par le module principal `src/video_processor.py`.

Le traitement vidéo repose sur plusieurs modules complémentaires :

| Module | Fonction |
|---|---|
| `video_processor.py` | Orchestration du traitement vidéo |
| `compliance.py` | Analyse de la conformité |
| `tracker.py` | Suivi et identification des travailleurs |
| `alerts.py` | Gestion des alertes |
| `logger.py` | Enregistrement des événements |
| `visualization.py` | Affichage des détections et annotations |

### 6. Limites

Les performances du système peuvent varier selon :

- La qualité et la résolution de la vidéo.
- L'éclairage et les conditions de visibilité.
- La distance entre la caméra et les travailleurs.
- Les occultations de la tête ou du casque.
- Les mouvements des travailleurs.
- La qualité des détections et du suivi des identifiants.

Une tête partiellement cachée ou un casque difficilement visible peut entraîner une incertitude dans l'analyse de conformité.

### 7. Conclusion

Le modèle YOLOv8n constitue le composant de détection du système Industrial Safety Monitor. Associé aux modules de suivi, d'analyse de conformité, d'alerte et de journalisation, il permet de traiter des vidéos de chantier et d'identifier les situations de non-conformité liées au port du casque.