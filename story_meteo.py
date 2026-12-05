#!/usr/bin/env python3
"""Story Instagram quotidienne selon la météo du jour à Frépillon (95).

- Récupère la prévision du jour (Open-Meteo, gratuit, sans clé).
- Choisit une image parmi : soleil / vent / nuages / pluie.
- Publie l'image en story via l'API Instagram (compte Créateur).

Tourne dans le cloud (GitHub Actions) : rien à laisser allumé.

Usage :
    python3 story_meteo.py --dry-run       # affiche la météo et l'image choisie, ne publie rien
    python3 story_meteo.py                 # publie la story (une seule fois par jour)
    python3 story_meteo.py --force         # republie même si déjà fait aujourd'hui
    python3 story_meteo.py --pas-avant 8   # ne publie pas avant 8h (heure de Paris)

Configuration (variables d'environnement, ou fichier config.env à côté du script) :
    IG_ACCESS_TOKEN   jeton longue durée Instagram
    IMAGE_BASE_URL    adresse publique du dossier contenant les 4 images
"""
import argparse
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

ICI = Path(__file__).resolve().parent
CONFIG = ICI / "config.env"
ETAT = ICI / "etat.json"            # public (aucun secret dedans)
JOURNAL = ICI / "story_meteo.log"   # public (aucun secret dedans)
JETON = ICI / "jeton.txt"           # SECRET : jeton renouvelé, jamais publié

PARIS = ZoneInfo("Europe/Paris")

# Frépillon (Val-d'Oise)
LATITUDE = 49.0503
LONGITUDE = 2.2047

# Heures de journée prises en compte (8h -> 20h)
HEURE_DEBUT, HEURE_FIN = 8, 20

# Seuils de décision (modifiables)
SEUIL_PLUIE_MM = 1.0          # cumul de pluie en journée (mm)
SEUIL_HEURES_PLUIE = 3        # ou nombre d'heures pluvieuses
SEUIL_RAFALES_KMH = 50        # rafales max
SEUIL_VENT_KMH = 30           # vent moyen max
SEUIL_NUAGES_PCT = 50         # couverture nuageuse moyenne au-delà = nuages

# Deux API possibles selon le type de jeton :
# - connexion unifiée (jeton utilisateur système, n'expire jamais) -> graph.facebook.com
# - connexion Instagram (jeton 60 jours, renouvelable)             -> graph.instagram.com
API_HOTES = ["https://graph.facebook.com/v21.0", "https://graph.instagram.com/v21.0"]
IG_USER_ID_DEFAUT = "17841400196592721"  # franck_en_roue_libre


def maintenant():
    return dt.datetime.now(PARIS)


def log(msg):
    ligne = f"{maintenant():%Y-%m-%d %H:%M:%S}  {msg}"
    print(ligne)
    with JOURNAL.open("a", encoding="utf-8") as f:
        f.write(ligne + "\n")


def lire_config():
    conf = {}
    if CONFIG.exists():
        for ligne in CONFIG.read_text(encoding="utf-8").splitlines():
            ligne = ligne.strip()
            if ligne and not ligne.startswith("#") and "=" in ligne:
                k, v = ligne.split("=", 1)
                conf[k.strip()] = v.strip().strip('"').strip("'")
    for k in ("IG_ACCESS_TOKEN", "IMAGE_BASE_URL", "IG_USER_ID"):
        if os.environ.get(k):
            conf[k] = os.environ[k]
    return conf


def lire_etat():
    if ETAT.exists():
        return json.loads(ETAT.read_text(encoding="utf-8"))
    return {}


def ecrire_etat(etat):
    etat.pop("jeton", None)  # sécurité : jamais de secret dans etat.json
    ETAT.write_text(json.dumps(etat, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def http(url, methode="GET", donnees=None):
    corps = urllib.parse.urlencode(donnees).encode() if donnees else None
    req = urllib.request.Request(url, data=corps, method=methode)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")
        raise RuntimeError(f"HTTP {e.code} sur {url.split('?')[0]} : {detail}") from None


# ---------------------------------------------------------------- Météo

def meteo_du_jour():
    params = {
        "latitude": LATITUDE,
        "longitude": LONGITUDE,
        "hourly": "precipitation,weather_code,cloud_cover,wind_speed_10m,wind_gusts_10m",
        "timezone": "Europe/Paris",
        "forecast_days": 1,
    }
    d = http("https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode(params))
    h = d["hourly"]
    idx = [i for i, t in enumerate(h["time"]) if HEURE_DEBUT <= int(t[11:13]) <= HEURE_FIN]

    pluie_mm = sum(h["precipitation"][i] or 0 for i in idx)
    # Heure pluvieuse = au moins 0,2 mm prévu, ou code WMO de pluie modérée ou plus
    # (63-67 pluie, 71-77 neige, 80-86 averses, 95-99 orage). La bruine (51-57) et la
    # pluie faible (61) sans cumul mesurable sont ignorées : ciel gris -> « nuages ».
    heures_pluie = sum(
        1 for i in idx
        if (h["precipitation"][i] or 0) >= 0.2 or (h["weather_code"][i] or 0) >= 63
    )
    nuages = sum(h["cloud_cover"][i] or 0 for i in idx) / len(idx)
    vent = max(h["wind_speed_10m"][i] or 0 for i in idx)
    rafales = max(h["wind_gusts_10m"][i] or 0 for i in idx)
    return {
        "pluie_mm": round(pluie_mm, 1),
        "heures_pluie": heures_pluie,
        "nuages_pct": round(nuages),
        "vent_kmh": round(vent),
        "rafales_kmh": round(rafales),
    }


def choisir_image(m):
    if m["pluie_mm"] >= SEUIL_PLUIE_MM or m["heures_pluie"] >= SEUIL_HEURES_PLUIE:
        return "pluie"
    if m["rafales_kmh"] >= SEUIL_RAFALES_KMH or m["vent_kmh"] >= SEUIL_VENT_KMH:
        return "vent"
    if m["nuages_pct"] <= SEUIL_NUAGES_PCT:
        return "soleil"
    return "nuages"


# ---------------------------------------------------------------- Instagram

def lire_jeton(conf):
    jeton = (JETON.read_text().strip() if JETON.exists() else "") or conf.get("IG_ACCESS_TOKEN")
    if not jeton:
        raise RuntimeError("IG_ACCESS_TOKEN manquant (secret GitHub ou config.env)")
    return jeton


def detecter_api(jeton, user_id):
    """Trouve l'API qui accepte ce jeton et renvoie (hôte, nom du compte)."""
    erreurs = []
    for hote in API_HOTES:
        try:
            r = http(f"{hote}/{user_id}?" + urllib.parse.urlencode(
                {"fields": "id,username", "access_token": jeton}))
            return hote, r.get("username", "?")
        except RuntimeError as e:
            erreurs.append(str(e))
    raise RuntimeError("Jeton refusé par Instagram : " + " | ".join(erreurs))


def renouveler_si_besoin(jeton, hote, etat):
    """Seuls les jetons « connexion Instagram » (60 jours) se renouvellent ; on le fait chaque
    semaine. Le nouveau jeton est écrit dans jeton.txt (secret, jamais publié) ; dans GitHub
    Actions, le workflow le recopie dans le secret IG_ACCESS_TOKEN."""
    if "graph.instagram.com" not in hote:
        return jeton  # jeton utilisateur système : n'expire jamais
    dernier = etat.get("jeton_renouvele_le")
    if dernier and (maintenant().date() - dt.date.fromisoformat(dernier)).days < 7:
        return jeton
    try:
        r = http("https://graph.instagram.com/refresh_access_token?" + urllib.parse.urlencode(
            {"grant_type": "ig_refresh_token", "access_token": jeton}))
        jeton = r["access_token"]
        JETON.write_text(jeton)
        etat["jeton_renouvele_le"] = maintenant().date().isoformat()
        ecrire_etat(etat)
        log("Jeton Instagram renouvelé.")
    except Exception as e:  # on continue avec l'ancien jeton, encore valide
        log(f"Avertissement : renouvellement du jeton impossible ({e})")
    return jeton


def publier_story(conf, etat, url_image):
    jeton = lire_jeton(conf)
    user_id = conf.get("IG_USER_ID") or IG_USER_ID_DEFAUT
    hote, compte = detecter_api(jeton, user_id)
    jeton = renouveler_si_besoin(jeton, hote, etat)

    conteneur = http(f"{hote}/{user_id}/media", "POST", {
        "media_type": "STORIES",
        "image_url": url_image,
        "access_token": jeton,
    })["id"]

    for _ in range(30):  # attendre qu'Instagram ait traité l'image
        statut = http(f"{hote}/{conteneur}?" + urllib.parse.urlencode(
            {"fields": "status_code", "access_token": jeton})).get("status_code")
        if statut == "FINISHED":
            break
        if statut == "ERROR":
            raise RuntimeError("Instagram a refusé l'image (statut ERROR)")
        time.sleep(5)

    r = http(f"{hote}/{user_id}/media_publish", "POST", {
        "creation_id": conteneur,
        "access_token": jeton,
    })
    return r["id"], compte


# ---------------------------------------------------------------- Main

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--dry-run", action="store_true", help="ne publie rien")
    p.add_argument("--force", action="store_true", help="publie même si déjà fait aujourd'hui")
    p.add_argument("--pas-avant", type=int, metavar="HEURE",
                   help="ne fait rien avant cette heure (heure de Paris)")
    args = p.parse_args()

    conf = lire_config()
    etat = lire_etat()
    now = maintenant()
    aujourdhui = now.date().isoformat()

    if args.pas_avant is not None and now.hour < args.pas_avant:
        print(f"Il est {now:%H:%M} à Paris, trop tôt (avant {args.pas_avant}h) : rien à faire.")
        return

    if not args.dry_run and not args.force and etat.get("derniere_publication") == aujourdhui:
        print("Story déjà publiée aujourd'hui, rien à faire.")
        return

    m = meteo_du_jour()
    image = choisir_image(m)
    log(f"Météo Frépillon {aujourdhui} : {m} -> image « {image} »")

    if args.dry_run:
        if conf.get("IG_ACCESS_TOKEN") or JETON.exists():
            hote, compte = detecter_api(lire_jeton(conf), conf.get("IG_USER_ID") or IG_USER_ID_DEFAUT)
            log(f"Jeton OK : accès au compte @{compte} via {hote.split('/')[2]} (test, rien publié)")
        return

    base = conf.get("IMAGE_BASE_URL", "").rstrip("/")
    if not base:
        raise RuntimeError("IMAGE_BASE_URL manquant")
    media_id, compte = publier_story(conf, etat, f"{base}/{image}.jpg")
    etat["derniere_publication"] = aujourdhui
    etat["derniere_image"] = image
    ecrire_etat(etat)
    log(f"Story publiée sur @{compte} (id {media_id}).")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        log(f"ERREUR : {e}")
        sys.exit(1)
