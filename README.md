# Industrial Safety Monitor
## Détection et suivi du port du casque de sécurité

### 1. Présentation

Industrial Safety Monitor est un système de vision par ordinateur destiné à détecter le port du casque de sécurité sur les travailleurs dans des séquences vidéos.

Le projet utilise un modèle YOLOv8n pour détecter les personnes et les têtes avec ou sans casque. Il associe les détections aux travailleurs, suit leurs identifiants au fil de la vidéo et analyse leur conformité.

### 2. Fonctionnalités

- Détection des têtes avec casque et sans casque.
- Détection des personnes avec casque et sans casque.
- Association entre les détections de la tête et celles de la personne.
- Suivi des travailleurs et attribution d'identifiants.
- Comptage des travailleurs uniques dans chaque vidéo.
- Identification des situations de non-conformité.
- Génération d'une vidéo annotée.
- Enregistrement des événements dans un fichier CSV.

### 3. Technologies utilisées

- Python 3.11
- YOLOv8n
- Ultralytics
- PyTorch
- OpenCV
- Pandas
- PyYAML
- Matplotlib

### 4. Structure du projet

```text
Industrial-Safety-Monitor-ISERT/
│
├── .venv/
├── config/
├── dataset/
│   ├── images/
│   │   ├── train/
│   │   └── val/
│   ├── labels/
│   │   ├── train/
│   │   └── val/
│   ├── original_dataset/
│   ├── data.yaml
│   └── Safety Helmet Wearing Dataset.zip
│
├── docs/
├── models/
│   └── best.pt
│
├── results/
│   ├── csv/
│   ├── logs/
│   ├── screenshots/
│   └── videos/
│
├── src/
│   ├── alerts.py
│   ├── compliance.py
│   ├── logger.py
│   ├── tracker.py
│   ├── video_processor.py
│   └── visualization.py
│
└── videos/

```

### 5. Classes détectées

Le modèle utilise quatre classes :

| ID | Classe | Description |
|---|---|---|
| 0 | head_with_helmet | Tête portant un casque |
| 1 | head | Tête sans casque |
| 2 | person_with_helmet | Personne portant un casque |
| 3 | person_no_helmet | Personne sans casque |

### 6. Installation et environnement

Le projet utilise un environnement virtuel Python.

Pour l'activer sous Windows PowerShell :

```powershell
.\.venv\Scripts\Activate.ps1
```

Vérifier la version de Python :

```powershell
python --version
```

Les principales bibliothèques utilisées sont : 
PyTorch, Ultralytics, OpenCV, Pandas, PyYAML et Matplotlib.

Le modèle entraîné est placé dans :

```text
models/best.pt
```

La configuration du dataset est placée dans :

```text
dataset/data.yaml
```

### 7. Exécution du programme

Depuis le dossier racine du projet, activer l'environnement virtuel puis lancer :

```powershell
python -m src.video_processor --video .\videos\VID_1.mp4
```

Pour analyser une autre vidéo, remplacer `VID_1.mp4` par le nom du fichier souhaité.

Exemple :

```powershell
python -m src.video_processor --video .\videos\VID_4.mp4
```

Pour afficher l'aide :

```powershell
python -m src.video_processor --help
```

### 8. Résultats générés

Après le traitement, les résultats sont organisés dans le dossier `results/`.

- `results/videos/` : vidéos annotées.
- `results/csv/` : journaux des événements de non-conformité.
- `results/screenshots/` : captures d'écran originales et annotées.
- `results/logs/` : fichiers de configuration et de suivi.

Chaque vidéo traitée produit une vidéo annotée et un fichier CSV associé.

### 9. Vidéos de test

Le projet contient huit vidéos de test :

- VID_1.mp4
- VID_2.mp4
- VID_3.mp4
- VID_4.mp4
- VID_5.mp4
- VID_6.mp4
- VID_7.mp4
- VID_8.mp4

Les résultats détaillés de ces tests sont présentés dans le document `BILAN_TESTS.md`.

### 10. Objectif du projet

L'objectif est de contribuer à la surveillance de la sécurité sur les chantiers grâce à la détection automatique du port du casque, au suivi des travailleurs et à la génération d'un journal des situations de non-conformité.