"""Info ou intox ? : formule de score de référence (Python, sans dépendance).

`docagent/app/intox.py` (dépôt ya-rabi-compile) doit calculer le score EXACTEMENT comme ceci :
copiez `CRITERES`, `SEUILS`, `NIVEAUX`, `points_pour` et `calculer_score` tels quels.
Le repli local de la page (analyzer.js) applique la même formule ; la commande ci-dessous vérifie l'accord.

Usage :
  node defis/info-ou-intox/check.mjs --json | py defis/info-ou-intox/score_reference.py
  (relit chaque résultat de analyzer.js, refait le calcul en Python, échoue au moindre écart)
  py defis/info-ou-intox/score_reference.py --serveur reponse.json
  (vérifie une réponse réelle de POST /api/intox : forme du contrat + score recalculé)
"""
import json
import sys

# (id, poids, décidé par). L'ordre est celui de l'affichage.
CRITERES = [
    ("source", 20, "règle"),
    ("lien", 5, "règle"),
    ("auteur_date", 10, "règle"),
    ("sensationnel", 15, "règle"),
    ("chiffres", 10, "règle"),
    ("dates", 5, "règle"),
    ("contradictions", 10, "IA"),
    ("precision", 15, "IA"),
    ("emotion", 10, "IA"),
    ("musee", 15, "règle"),  # bonus / malus, pas un poids ordinaire
]
POIDS = {cid: poids for cid, poids, _ in CRITERES}
MUSEE_BONUS, MUSEE_MALUS = 5, -15
SEUILS = {"fiable": 75, "a_verifier": 45, "max_non_verifies": 3}
NIVEAUX = {
    "fiable": "plutôt fiable",
    "a_verifier": "à vérifier",
    "douteux": "douteux",
    "insuffisant": "pas assez d'éléments pour juger",
}
ETATS = ("ok", "probleme", "non_verifie")


def points_pour(cid: str, etat: str) -> int:
    """ok → son poids ; probleme → 0 ; non_verifie → 0 (jamais compté comme ok).
    Critère musee : ok → +5, probleme → −15, non_verifie → 0."""
    if etat not in ETATS:
        raise ValueError(f"état inconnu : {etat!r}")
    if cid == "musee":
        return {"ok": MUSEE_BONUS, "probleme": MUSEE_MALUS, "non_verifie": 0}[etat]
    return POIDS[cid] if etat == "ok" else 0


def niveau_pour(score: int, non_verifies: int) -> str:
    if non_verifies > SEUILS["max_non_verifies"]:
        return NIVEAUX["insuffisant"]
    if score >= SEUILS["fiable"]:
        return NIVEAUX["fiable"]
    if score >= SEUILS["a_verifier"]:
        return NIVEAUX["a_verifier"]
    return NIVEAUX["douteux"]


def calculer_score(etats: dict) -> dict:
    """etats : {id_critère: "ok" | "probleme" | "non_verifie"} pour les 10 critères.
    Pas de renormalisation : un critère non vérifié rapporte 0, le score reste sur 100."""
    manquants = set(POIDS) - set(etats)
    if manquants:
        raise ValueError(f"critères manquants : {sorted(manquants)}")
    total = sum(points_pour(cid, etats[cid]) for cid in POIDS)
    score = max(0, min(100, total))
    non_verifies = sum(1 for cid in POIDS if etats[cid] == "non_verifie")
    return {
        "score": score,
        "niveau": niveau_pour(score, non_verifies),
        "criteres_verifies": len(POIDS) - non_verifies,
        "criteres_non_verifies": non_verifies,
    }


def ecarts(resultat: dict) -> list:
    """Compare un résultat (de analyzer.js ou du serveur) au calcul de référence."""
    erreurs = []
    criteres = resultat.get("criteres") or []
    etats = {c.get("id"): c.get("etat") for c in criteres}
    for c in criteres:
        attendu = points_pour(c["id"], c["etat"])
        if c.get("points") != attendu:
            erreurs.append(f"{c['id']} ({c['etat']}) : points {c.get('points')} au lieu de {attendu}")
    ref = calculer_score(etats)
    for cle, val in ref.items():
        if resultat.get(cle) != val:
            erreurs.append(f"{cle} : {resultat.get(cle)!r} au lieu de {val!r}")
    return erreurs


def forme_contrat(r: dict) -> list:
    """Les champs que la page exige pour passer en mode serveur (voir formeValide dans main.js)."""
    erreurs = []
    for cle, typ in (("score", (int, float)), ("niveau", str), ("criteres_verifies", int),
                     ("criteres_non_verifies", int), ("criteres", list), ("incertain", list)):
        if not isinstance(r.get(cle), typ):
            erreurs.append(f"champ {cle!r} absent ou du mauvais type")
    for c in r.get("criteres") or []:
        if not isinstance(c.get("label"), str) or c.get("etat") not in ETATS or not isinstance(c.get("points"), (int, float)):
            erreurs.append(f"critère {c.get('id')!r} : label, etat ou points invalide")
    if r.get("niveau") not in NIVEAUX.values():
        erreurs.append(f"niveau {r.get('niveau')!r} : doit être un des 4 libellés français")
    return erreurs


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) == 3 and sys.argv[1] == "--serveur":
        with open(sys.argv[2], encoding="utf-8") as f:
            r = json.load(f)
        erreurs = forme_contrat(r) + ecarts(r)
        print("OK   réponse serveur conforme" if not erreurs else "\n".join(f"FAIL {e}" for e in erreurs))
        return 1 if erreurs else 0

    lignes = json.load(sys.stdin.buffer)
    echecs = 0
    for ligne in lignes:
        erreurs = ecarts(ligne["resultat"])
        ref = calculer_score({c["id"]: c["etat"] for c in ligne["resultat"]["criteres"]})
        etiquette = f"{ligne['preset']:<9} {ligne['lang']}"
        if erreurs:
            echecs += 1
            print(f"FAIL {etiquette}  " + " ; ".join(erreurs))
        else:
            print(f"OK   {etiquette}  JS {ligne['resultat']['score']:>3} = Python {ref['score']:>3}  {ref['niveau']}")
    return 1 if echecs else 0


if __name__ == "__main__":
    sys.exit(main())
