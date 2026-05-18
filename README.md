# Dashboard ANSYS — Plaque trouée

Ce projet contient un dashboard Streamlit pour exploiter les résultats ANSYS d'une plaque trouée soumise à une traction uniaxiale.

## Objectif

Comparer l'influence du diamètre du trou sur les contraintes maximales :

- `d = 10 mm`
- `d = 20 mm`

Le dashboard calcule automatiquement :

- contrainte de Von Mises maximale ;
- contrainte normale maximale selon X ;
- facteur de concentration `Kt` ;
- comparaison avec la théorie ;
- erreur absolue ;
- erreur relative ;
- graphiques comparatifs ;
- export CSV.

## Structure du projet

```text
ansys_plaque_trouee_dashboard/
├── app.py
├── resultats_ansys.csv
├── requirements.txt
└── README.md
```

## Lancer en local

Installer les dépendances :

```bash
pip install -r requirements.txt
```

Lancer le dashboard :

```bash
streamlit run app.py
```

## Format du fichier CSV

Le fichier `resultats_ansys.csv` doit contenir les colonnes suivantes :

```csv
diametre_mm,sigma_vm_mpa,sigma_x_max_mpa,sigma_x_min_mpa,zone_critique
10,398.00,105.37,-181.34,Bord du trou
20,407.94,128.53,-186.06,Bord du trou
```

## Déploiement sur Streamlit Cloud

1. Créer un dépôt GitHub.
2. Ajouter les fichiers du projet.
3. Aller sur Streamlit Cloud.
4. Cliquer sur **New app**.
5. Choisir le dépôt GitHub.
6. Sélectionner :
   - Branch : `main`
   - Main file path : `app.py`
7. Cliquer sur **Deploy**.

## Commandes GitHub

```bash
git init
git add .
git commit -m "Add ANSYS dashboard"
git branch -M main
git remote add origin https://github.com/USERNAME/ansys-plaque-trouee-dashboard.git
git push -u origin main
```

Remplace `USERNAME` par ton nom GitHub.
