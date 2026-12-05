# Story météo quotidienne — Frépillon

Chaque jour vers **8h30 (heure de Paris)**, un robot GitHub, dans le cloud et gratuit :
1. récupère la prévision du jour (8h–20h) pour Frépillon via Open-Meteo ;
2. choisit l'image correspondante ;
3. la publie en story sur ton compte Instagram Créateur.

**Ton ordinateur n'a pas besoin d'être allumé.** Tout se passe sur les serveurs de GitHub.

> GitHub peut lancer les tâches planifiées avec quelques minutes de retard (parfois jusqu'à 15–30 min aux heures chargées). La story partira donc entre 8h30 et 9h environ.

## Règles de choix (par ordre de priorité)

| Image | Condition (entre 8h et 20h) |
|---|---|
| 🌧️ `pluie.jpg` | ≥ 1 mm de pluie **ou** ≥ 3 heures pluvieuses (neige et orage inclus) |
| 💨 `vent.jpg` | rafales ≥ 50 km/h **ou** vent moyen ≥ 30 km/h |
| ☀️ `soleil.jpg` | couverture nuageuse moyenne ≤ 50 % |
| ☁️ `nuages.jpg` | tous les autres cas |

Les seuils se règlent en haut de `story_meteo.py` (`SEUIL_...`).

---

## Mise en place (une seule fois, ~30 min)

### 1. Obtenir le jeton Instagram (API Meta) — déjà fait le 05/12/2026
1. Va sur developers.facebook.com : app **Story Meteo**, cas d'usage « Gérer les messages et les contenus sur Instagram ».
2. Meta exige un **portefeuille business**. Il est relié à l'app.
3. Dans **API setup with Unified login** :
   - étape 1, une configuration « API Instagram (connexion unifiée) » est sélectionnée ;
   - étape 2, le compte @franck_en_roue_libre est ajouté. Le bouton **Générer un token** donne le jeton.
4. Ce jeton (jeton utilisateur système) **n'expire jamais**.

### 2. Créer le dépôt GitHub
1. Crée un compte sur github.com si tu n'en as pas.
2. **New repository**, nom `story-meteo`, visibilité **Public**. Le dépôt doit être public pour qu'Instagram puisse lire les images.
3. **Add file → Upload files** : glisse **tout le contenu** de ce dossier (`story_meteo.py`, `images/`, `.github/`, `.gitignore`, `LISEZMOI.md`), puis **Commit changes**.
   - Le dossier `.github` est caché sur Mac. Dans le Finder, appuie sur **Cmd + Maj + .** pour l'afficher.
   - N'envoie **jamais** de fichier `config.env` ni `jeton.txt`.

### 3. Ajouter le secret
Dans le dépôt : **Settings → Secrets and variables → Actions → New repository secret**.
- Nom : `IG_ACCESS_TOKEN`
- Valeur : le jeton Instagram de l'étape 1

Le secret est chiffré par GitHub : personne ne peut le voir, même si le dépôt est public.
Si tu régénères un jeton un jour, il suffit de modifier ce secret.

### 4. Tester
Dans le dépôt : **Actions → Story météo → Run workflow**.
- `test` : affiche la météo et l'image choisie dans le journal, sans rien publier.
- `publier` : publie la story du jour, si ce n'est pas déjà fait.

C'est fini. Le robot tourne ensuite tout seul chaque matin.

---

## Suivi
- **Actions** (onglet du dépôt) : chaque exécution, avec ✅ ou ❌. GitHub t'envoie un e-mail en cas d'échec.
- `story_meteo.log` : historique (météo, image choisie, publication ou erreur).
- `etat.json` : date de la dernière publication.

Le robot enregistre l'historique chaque jour dans le dépôt. Ça garde aussi le dépôt « actif » : GitHub met en pause les tâches planifiées d'un dépôt public sans activité depuis 60 jours.

## Changer une image
Remplace le fichier dans `images/` sur GitHub (**Add file → Upload files**) en gardant le même nom : `soleil.jpg`, `vent.jpg`, `nuages.jpg` ou `pluie.jpg`.

Les images actuelles faisaient environ 360×640 px à l'origine. Elles ont été agrandies en 1080×1920 (format story) et sont donc un peu floues. Remplace-les par les originaux en haute définition si tu les as.

## Mettre en pause
**Actions → Story météo → ⋯ → Disable workflow**. Même endroit pour réactiver.
