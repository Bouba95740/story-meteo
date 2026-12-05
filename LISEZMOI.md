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

### 1. Obtenir le jeton Instagram (API Meta)
1. Va sur developers.facebook.com, connecte-toi, puis **Mes apps → Créer une app**.
2. Cas d'usage : **« Gérer les messages et le contenu sur Instagram »** (API Instagram).
3. Dans **Configuration de l'API avec connexion Instagram**, ajoute ton compte Instagram (Créateur), puis clique sur **Générer un jeton**.
   Les autorisations nécessaires sont `instagram_business_basic` et `instagram_business_content_publish`.
4. Copie le jeton (une longue chaîne). Il est valable 60 jours et sera renouvelé automatiquement chaque semaine.

> L'app peut rester en mode « Développement », puisque tu publies uniquement sur ton propre compte.

### 2. Créer le dépôt GitHub
1. Crée un compte sur github.com si tu n'en as pas.
2. **New repository**, nom `story-meteo`, visibilité **Public**. Le dépôt doit être public pour qu'Instagram puisse lire les images.
3. **Add file → Upload files** : glisse **tout le contenu** de ce dossier (`story_meteo.py`, `images/`, `.github/`, `.gitignore`, `LISEZMOI.md`), puis **Commit changes**.
   - Le dossier `.github` est caché sur Mac. Dans le Finder, appuie sur **Cmd + Maj + .** pour l'afficher.
   - N'envoie **jamais** de fichier `config.env` ni `jeton.txt`.

### 3. Ajouter les secrets
Dans le dépôt : **Settings → Secrets and variables → Actions → New repository secret**.

| Nom | Valeur |
|---|---|
| `IG_ACCESS_TOKEN` | le jeton Instagram de l'étape 1 |
| `GH_PAT` | un jeton GitHub qui permet au robot d'enregistrer le jeton Instagram renouvelé (voir ci-dessous) |

**Créer le `GH_PAT` :** clique sur ta photo → **Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token**.
- Repository access : **Only select repositories** → `story-meteo`
- Permissions → Repository permissions → **Secrets : Read and write**
- Expiration : la plus longue possible (ou « No expiration »)

Sans `GH_PAT`, tout fonctionne aussi, mais il faudra régénérer le jeton Instagram à la main tous les 60 jours.

Les secrets sont chiffrés par GitHub : personne ne peut les voir, même si le dépôt est public.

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
