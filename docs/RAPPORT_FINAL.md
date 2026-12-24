# RAPPORT FINAL
# Industrial Safety Monitor
## Détection et comptage des casques de chantier par vision par ordinateur

**Projet :** Vision par Ordinateur  
**Sujet 20 :** Industrial Safety Monitor  
**Architecture utilisée :** YOLOv8n

---

# 1. Introduction

La sécurité des travailleurs constitue un enjeu essentiel dans les environnements industriels et les chantiers de construction. Le port des équipements de protection individuelle, notamment le casque de sécurité, permet de réduire les risques de blessures à la tête.

Cependant, la surveillance du respect de ces règles nécessite généralement une intervention humaine continue.

Dans ce contexte, ce projet propose un système automatisé de surveillance fondé sur la vision par ordinateur et l'intelligence artificielle.

Le système Industrial Safety Monitor utilise un modèle YOLOv8n pour détecter les personnes et les têtes avec ou sans casque dans des vidéos. Il intègre également un mécanisme de suivi des travailleurs, une analyse de conformité et un système de journalisation des événements.

# 2. Problématique

Comment développer un système capable de détecter automatiquement les travailleurs portant ou ne portant pas de casque de sécurité, de suivre leurs identifiants dans une vidéo et d'enregistrer les situations de non-conformité ?

Le système doit notamment répondre aux besoins suivants :

- Détecter les personnes et les têtes.
- Identifier les têtes avec casque et sans casque.
- Associer les détections des têtes aux personnes correspondantes.
- Attribuer un identifiant stable à chaque travailleur suivi.
- Éviter de compter plusieurs fois le même travailleur dans une séquence.
- Identifier et enregistrer les situations de non-conformité.
- Produire une vidéo annotée et un journal des événements.

# 3. Objectifs du projet

L'objectif principal est de concevoir un système de surveillance automatique du port du casque de chantier.

Les objectifs spécifiques sont :

1. Utiliser un modèle de détection d'objets basé sur YOLOv8n.
2. Détecter quatre catégories liées aux personnes et aux casques.
3. Associer les détections de la tête et du corps.
4. Suivre les travailleurs dans les séquences vidéo.
5. Analyser leur état de conformité.
6. Générer des alertes et enregistrer les événements.
7. Évaluer le système sur huit vidéos de test.

# 4. Environnement technique

Le projet a été développé avec les technologies suivantes :

| Technologie | Utilisation |
|---|---|
| Python 3.11 | Langage de programmation |
| YOLOv8n | Détection d'objets |
| Ultralytics | Chargement et utilisation du modèle |
| PyTorch | Framework d'apprentissage profond |
| OpenCV | Lecture et traitement vidéo |
| Pandas | Gestion des données CSV |
| PyYAML | Lecture des fichiers de configuration |
| Matplotlib | Outils de visualisation |

L'environnement Python est isolé dans un environnement virtuel `.venv`.

Le système a été exécuté sur une configuration PyTorch CPU, sans utilisation de CUDA.

# 5. Dataset

Le projet utilise un dataset consacré à la détection du port du casque de sécurité.

Les données sont organisées en deux ensembles :

| Ensemble | Nombre d'images |
|---|---:|
| Entraînement | 3 999 |
| Validation | 1 000 |
| Total | 4 999 |

Les images sont accompagnées de leurs annotations au format YOLO.

Le fichier de configuration du dataset est :

`dataset/data.yaml`

## 5.1 Classes utilisées

Le modèle comporte quatre classes :

| ID | Classe | Description |
|---|---|---|
| 0 | head_with_helmet | Tête avec casque |
| 1 | head | Tête sans casque |
| 2 | person_with_helmet | Personne avec casque |
| 3 | person_no_helmet | Personne sans casque |

Cette organisation permet d'exploiter les informations concernant la tête et la personne pour analyser le port du casque.

# 6. Architecture du système

Le système est organisé en plusieurs modules Python indépendants qui assurent les différentes étapes du traitement.

| Module | Responsabilité |
|---|---|
| `video_processor.py` | Traitement principal des vidéos |
| `compliance.py` | Analyse de la conformité |
| `tracker.py` | Suivi et identification des travailleurs |
| `alerts.py` | Gestion des alertes |
| `logger.py` | Enregistrement des événements |
| `visualization.py` | Visualisation des résultats |

Le modèle entraîné est stocké dans :

`models/best.pt`

## 6.1 Fonctionnement général

Le fonctionnement du système peut être résumé par les étapes suivantes :

1. Chargement du modèle YOLOv8n.
2. Lecture de la vidéo image par image.
3. Détection des personnes et des têtes.
4. Association des informations relatives aux personnes et aux têtes.
5. Suivi des travailleurs et attribution des identifiants.
6. Analyse de la conformité.
7. Génération des annotations visuelles et des alertes.
8. Enregistrement des événements dans un fichier CSV.
9. Exportation de la vidéo annotée.

# 7. Analyse de conformité

Le système exploite les classes détectées pour analyser le port du casque.

Les catégories principales utilisées sont :

- `person_with_helmet` : personne détectée avec casque.
- `person_no_helmet` : personne détectée sans casque.
- `head_with_helmet` : tête détectée avec casque.
- `head` : tête détectée sans casque.

L'analyse prend en compte les informations disponibles sur la personne et sa tête afin de déterminer son état de conformité.

Les situations incertaines peuvent être signalées pour vérification plutôt que considérées automatiquement comme conformes ou non conformes.

# 8. Suivi des travailleurs

Le suivi vidéo permet de conserver un identifiant associé à chaque travailleur pendant son apparition dans la séquence.

Cette fonctionnalité permet :

- De suivre les travailleurs entre plusieurs images.
- De conserver des identifiants de suivi.
- De limiter les doubles comptages.
- D'associer les événements à un identifiant de travailleur.
- De produire un bilan par vidéo.

Le nombre de travailleurs uniques est calculé séparément pour chaque vidéo.

# 9. Résultats de performance du modèle

Les métriques issues des résultats d'entraînement précédemment enregistrés sont :

| Métrique | Résultat |
|---|---:|
| Précision | 0.89341 |
| Rappel | 0.79960 |
| mAP@50 | 0.87850 |
| mAP@50-95 | 0.59592 |
| Meilleure époque enregistrée | 20 |

Ces valeurs correspondent aux résultats d'entraînement antérieurs du modèle. Elles ne représentent pas une nouvelle évaluation réalisée lors de la reconstruction du projet.

# 10. Tests expérimentaux

Le système a été testé sur huit vidéos.

Les résultats obtenus sont présentés dans le tableau suivant :

| Vidéo | Images traitées | Travailleurs uniques | Travailleurs non conformes | Événements |
|---|---:|---:|---:|---:|
| VID_1 | 484 | 4 | 0 | 0 |
| VID_2 | 585 | 4 | 1 | 1 |
| VID_3 | 489 | 5 | 4 | 6 |
| VID_4 | 307 | 11 | 10 | 11 |
| VID_5 | 382 | 4 | 3 | 3 |
| VID_6 | 522 | 5 | 0 | 0 |
| VID_7 | 408 | 4 | 0 | 0 |
| VID_8 | 554 | 5 | 5 | 6 |
| **Total** | **3 731** | **42** | **23** | **27** |

Les totaux de travailleurs uniques et de travailleurs non conformes correspondent à la somme des résultats individuels des vidéos. Ils ne représentent pas nécessairement des individus distincts sur l'ensemble des séquences.

## 10.1 Analyse des résultats

Les huit vidéos ont été traitées et les résultats ont été vérifiés visuellement.

Les vidéos VID_1, VID_6 et VID_7 ne présentent aucun événement de non-conformité enregistré.

Les vidéos VID_2, VID_3, VID_4, VID_5 et VID_8 présentent des événements enregistrés dans leurs fichiers CSV.

Au total, 27 événements ont été enregistrés dans les huit fichiers CSV.

Ces résultats montrent le fonctionnement du système sur plusieurs séquences présentant des situations différentes.

# 11. Résultats visuels et journalisation

Pour chaque vidéo traitée, le système génère deux principaux résultats :

**Vidéo annotée :**

Le fichier vidéo contient les annotations visuelles produites pendant le traitement, notamment les détections et les informations de suivi.

**Fichier CSV :**

Le fichier CSV permet de conserver les événements enregistrés avec les informations disponibles :

- Identifiant du travailleur.
- Horodatage dans la vidéo.
- Temps en secondes.
- Événement.
- Statut.

Les résultats sont organisés dans les dossiers :

- `results/videos/`
- `results/csv/`
- `results/screenshots/`
- `results/logs/`

# 12. Limites du système

Malgré les résultats obtenus, certaines limites doivent être prises en compte.

## 12.1 Conditions de visibilité

La qualité des détections peut être affectée par les conditions d'éclairage, la résolution vidéo, la distance de la caméra et les occultations.

## 12.2 Occlusion de la tête

Lorsque la tête ou le casque est partiellement caché, le système peut rencontrer des difficultés pour déterminer correctement la conformité.

## 12.3 Suivi des identifiants

Les mouvements rapides, les croisements entre travailleurs et les occultations peuvent compliquer le maintien des identifiants.

## 12.4 Généralisation

Les performances observées sur les huit vidéos ne garantissent pas les mêmes résultats dans tous les environnements industriels. Des tests supplémentaires dans des conditions variées seraient nécessaires.

# 13. Perspectives d'amélioration

Plusieurs améliorations peuvent être envisagées :

- Enrichir le dataset avec davantage de situations et de conditions d'éclairage.
- Améliorer la détection des casques partiellement visibles.
- Évaluer le système sur davantage de vidéos.
- Optimiser le temps de traitement.
- Ajouter une interface de surveillance en temps réel.
- Développer un tableau de bord de statistiques.
- Améliorer les mécanismes de suivi et de réidentification.

# 14. Conclusion générale

Le projet Industrial Safety Monitor a permis de concevoir un système de vision par ordinateur destiné à surveiller automatiquement le port du casque de sécurité sur les chantiers.

En combinant YOLOv8n, le suivi des travailleurs, l'analyse de conformité, la gestion des alertes et la journalisation, le système permet de traiter des vidéos, d'identifier les travailleurs et d'enregistrer les situations de non-conformité.

Les expérimentations réalisées sur huit vidéos ont permis de traiter 3 731 images et d'enregistrer 27 événements de non-conformité.

Ce projet constitue une application pratique de la vision par ordinateur et de l'apprentissage profond au domaine de la sécurité industrielle.

# 15. Organisation des livrables

Les principaux éléments du projet sont :

- `models/best.pt` : modèle entraîné.
- `dataset/` : données et annotations.
- `src/` : modules Python.
- `videos/` : vidéos originales de test.
- `results/videos/` : vidéos annotées.
- `results/csv/` : journaux des événements.
- `results/screenshots/` : captures d'écran.
- `README.md` : documentation d'utilisation.
- `docs/FICHE_TECHNIQUE.md` : fiche technique du modèle.
- `docs/BILAN_TESTS.md` : bilan expérimental des huit vidéos.
- `docs/RAPPORT_FINAL.md` : rapport final du projet.