# Assistant d'Analyse de Documents IA 🤖

Il s'agit d'un système de **Génération Augmentée par Récupération (RAG)** construit avec Streamlit et LangChain. Il permet aux utilisateurs de télécharger n'importe quel document PDF et de poser des questions à son sujet. Le système utilise **Google Gemini** pour les embeddings et la génération de langage naturel.

## 🚀 Fonctionnalités
- **Base de Connaissances PDF** : Téléchargez plusieurs PDF pour créer un magasin de vecteurs local.
- **Gestionnaire de Documents** : Visualisez et supprimez des documents spécifiques de votre base de connaissances.
- **Recherche Ciblée** : Choisissez de concentrer la conversation sur un ou plusieurs documents spécifiques.
- **Interface Premium** : Interface de chat moderne avec avatars et historique de conversation persistant.
- **Persistance** : Les documents traités sont sauvegardés localement et rechargés automatiquement.

## 🛠️ Prérequis
- **Python 3.10+**
- **Clé API Google Gemini** : Obtenez-en une sur [Google AI Studio](https://aistudio.google.com/).

## 📦 Installation

1. **Clonez le dépôt** (si applicable) ou naviguez vers le dossier du projet.

2. **Créez un environnement virtuel** (recommandé) :
   ```powershell
   python -m venv .venv
   ```

3. **Activez l'environnement virtuel** :
   - **Windows** :
     ```powershell
     .\.venv\Scripts\activate
     ```
   - **Mac/Linux** :
     ```bash
     source .venv/bin/activate
     ```

4. **Installez les dépendances** :
   ```bash
   pip install -r requirements.txt
   ```

5. **Configuration de l'environnement** :
   Créez un fichier `.env` à la racine et ajoutez votre clé API :
   ```text
   GOOGLE_API_KEY=votre_cle_api_ici
   ```

## 🏃 Lancement de l'Application

Démarrez le serveur Streamlit en lançant :
```powershell
streamlit run appReal.py
```

## 📖 Comment l'utiliser

1. **Clé API** : Entrez votre clé API Google Gemini dans les paramètres de la barre latérale (ou utilisez le fichier `.env`).
2. **Téléchargement** : Glissez-déposez vos fichiers PDF dans le chargeur de la barre latérale.
3. **Traitement** : Cliquez sur le bouton **"Traiter les documents"**.
4. **Chat** : Posez vos questions dans la boîte de chat en bas de l'écran. Vous pouvez utiliser le menu "Recherche Ciblée" pour filtrer les documents sources.
