# -*- coding: utf-8 -*-
"""Le mail du nouveau système : quoi faire, dans l'ordre où on le fait.

Plus court que l'ancien. Il réutilise ses couleurs et sa pelouse, déjà
éprouvées dans les messageries et en thème sombre."""

from . import mail
from .mail import ENCRE, FOND, GRIS, TRAIT, VERT, _date_courte, _echap, _heures, _quand
from .systeme import COMPARAISON_JUSQU_A

JOKERS = {"wildcard": "Wildcard", "freehit": "Free Hit", "bboost": "Bench Boost",
          "3xc": "Triple Captain"}
MODE_D_EMPLOI = {
    "wildcard": "transferts illimités, l'équipe est gardée",
    "freehit": "équipe d'une seule journée, la tienne revient ensuite",
    "bboost": "les points du banc comptent",
    "3xc": "les points du capitaine comptent triple"}


def _s(n):
    return "s" if n > 1 else ""


def _transferts(c):
    return [f"{a['web_name']} → {b['web_name']}" for a, b in c["transferts"]]


def sujet(rec, maintenant=None):
    c, n = rec["systeme"], len(rec["systeme"]["transferts"])
    morceaux = [f"GW{rec['gw']}"]
    if c["joker"]:
        morceaux.append(JOKERS[c["joker"]])
    if n == 1:
        morceaux.append(_transferts(c)[0])
    elif c["joker"] != "freehit":
        morceaux.append(f"{n} transferts" if n else "on garde tout")
    morceaux += [f"{c['armband']['captain']['web_name']} capitaine",
                 _quand(_heures(rec.get("deadline"), maintenant))]
    return ("CHANGEMENT · " if rec.get("changements") else "") + " · ".join(morceaux)


def etapes(rec):
    """[(titre, quoi, note)] dans l'ordre des gestes à faire dans l'app."""
    c, out = rec["systeme"], []
    if c["joker"]:
        out.append(("Joker à activer", JOKERS[c["joker"]], MODE_D_EMPLOI[c["joker"]]))
    t = _transferts(c)
    if not t:
        out.append(("Transferts", "aucun", f"tu gardes {c['libres']} transfert{_s(c['libres'])} "
                                           f"gratuit{_s(c['libres'])}"))
    else:
        quand = "cette journée" if c["joker"] == "freehit" else "sur 5 journées"
        note = f"environ +{mail._nb(max(0.0, c['gain']), 1)} pts {quand}"
        if c["joker"] in ("wildcard", "freehit"):
            note += ", sans coût"
        elif c["cout"]:
            note += f", coût de −{c['cout']} pts à retirer"
        else:
            note += ", gratuit"
        out.append((f"{len(t)} transfert{_s(len(t))}", " · ".join(t), note))
    b = c["armband"]
    out.append(("Capitaine", b["captain"]["web_name"], f"vice-capitaine : {b['vice']['web_name']}"))
    return out


def notes(rec):
    c, out = rec["systeme"], []
    suite = [f"{JOKERS[j]} en GW{g}" for g, j in c["jokers_restants"].items() if g > rec["gw"]]
    if suite:
        out.append("Jokers ensuite : " + ", ".join(suite) + ".")
    doute = [p["web_name"] for p in c["xi"] + c["bench"]
             if c["surveiller"].get(str(p["id"]), 1) < 1]
    if doute:
        out.append("Présence incertaine : " + ", ".join(doute) + ". Vérifie avant la deadline.")
    out.append("Si tu as déjà fait des transferts ou activé un joker pour cette journée, "
               "ne suis pas ce mail : FPL ne me les montre pas avant la deadline.")
    return out


def comparaison(rec):
    if rec["gw"] > COMPARAISON_JUSQU_A:
        return None
    a = rec["systeme"]["ancien"]
    return (f"Ancien calcul, pour comparer jusqu'à la GW{COMPARAISON_JUSQU_A} : transfert "
            f"{a['transfert']}, capitaine {a['capitaine']}.")


def pied(rec, pieces=None):
    return ("Conseil du nouveau système, qui a battu l'ancien sur 5 des 6 saisons rejouées. "
            "Les points sont des estimations. "
            + (f"Pièce{_s(len(pieces))} jointe{_s(len(pieces))}, ancien calcul : "
               f"{', '.join(pieces)}. " if pieces else "")
            + f"Données connues au {_date_courte(rec.get('as_of'))}.")


def _corps(rec):
    c = rec["systeme"]
    return {"xi": c["xi"], "bench": c["bench"], "armband": c["armband"]}


def render_html(rec, maintenant=None, pieces=None):
    police = "-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Arial,sans-serif"
    c = rec["systeme"]

    def titre(t):
        return (f'<p class="sourdine" style="margin:24px 0 10px;font:800 11px/1.4 {police};'
                f'letter-spacing:.1em;text-transform:uppercase;color:{GRIS};">{_echap(t)}</p>')

    def bloc(contenu):
        return f'<tr><td style="padding:0 22px;">{contenu}</td></tr>'
    li = "".join(f'<li style="margin:0 0 8px;">{_echap(n)}</li>' for n in notes(rec))
    ancien = comparaison(rec)
    corps = f"""
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" class="page"
       style="background:#eef2f7;padding:18px 10px;"><tr><td align="center">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" class="feuille"
       style="max-width:600px;width:100%;background:{FOND};border-radius:16px;overflow:hidden;">
  <tr><td style="padding:20px 22px 16px;background:{VERT};">
    <div style="font:800 27px/1.1 {police};color:#ffffff;">GW{rec['gw']}</div>
    <div style="margin-top:5px;font:700 16px/1.4 {police};color:#ffffff;">
      {_echap(_quand(_heures(rec.get('deadline'), maintenant)).capitalize())} pour jouer.</div>
  </td></tr>
  {mail._changements_html(rec, titre, police)}
  {bloc(titre("Ce que tu fais") + mail._lignes_html(etapes(rec)).replace(" · ", "<br>"))}
  {bloc(titre(f"Ton équipe · environ {c['attendu']:.0f} points attendus") + mail._pelouse(_corps(rec)))}
  {bloc(titre("À savoir") + f'<ul class="encre" style="margin:0;padding-left:20px;font:400 14px/1.6 {police};color:{ENCRE};">{li}</ul>')}
  {bloc(titre("Tes ligues") + mail._ligues_html(dict(rec, chips=None))) if rec.get("leagues") else ""}
  <tr><td style="padding:20px 22px 24px;">
    <div class="separe sourdine" style="border-top:1px solid {TRAIT};padding-top:14px;
         font:400 12px/1.65 {police};color:{GRIS};">
      {_echap(ancien) + "<br><br>" if ancien else ""}{_echap(pied(rec, pieces))}</div>
  </td></tr>
</table></td></tr></table>"""
    return (f'<!doctype html><html lang="fr"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta name="color-scheme" content="light dark">'
            f'<meta name="supported-color-schemes" content="light dark">'
            f'<title>GW{rec["gw"]}</title><style>{mail.STYLE_SOMBRE}</style></head>'
            f'<body class="page" style="margin:0;padding:0;background:#eef2f7;">'
            f'{corps}</body></html>')


def render_texte(rec, maintenant=None, pieces=None):
    c = rec["systeme"]
    out = [f"GW{rec['gw']} — {_quand(_heures(rec.get('deadline'), maintenant))} pour jouer.", ""]
    if rec.get("changements"):
        out += ["ÇA A CHANGÉ DEPUIS LE PREMIER MAIL"]
        out += ["  - " + d.replace("**", "") for d in rec["changements"]] + [""]
    out.append("CE QUE TU FAIS")
    out += [f"  {i}. {t} : {q} ({n})" for i, (t, q, n) in enumerate(etapes(rec), 1)]
    out += ["", f"TON ÉQUIPE (environ {c['attendu']:.0f} points attendus)"]
    cap, vice = c["armband"]["captain"]["id"], c["armband"]["vice"]["id"]
    for et in (1, 2, 3, 4):
        noms = [p["web_name"] + (" (C)" if p["id"] == cap else " (V)" if p["id"] == vice else "")
                for p in sorted(c["xi"], key=lambda p: -p["ep"]) if p["element_type"] == et]
        out.append(f"  {mail.POS[et]:>3}  {' · '.join(noms)}")
    out.append("  Banc  " + " · ".join(f"{i}. {p['web_name']}" for i, p in enumerate(c["bench"], 1)))
    out += ["", "À SAVOIR"] + ["  - " + n for n in notes(rec)]
    if rec.get("leagues"):
        out += ["", "TES LIGUES"]
        for l in mail.ligues(rec):
            out += [f"  {l['nom']} : {l['rang']}, {l['ecart']}, {l['voisin']}"]
    if comparaison(rec):
        out += ["", comparaison(rec)]
    return "\n".join(out + ["", pied(rec, pieces)])
