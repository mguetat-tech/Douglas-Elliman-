#!/usr/bin/env python3
"""Étape 4 : apprend, valide sur des immeubles jamais vus, puis score aujourd'hui.

Le score n'est écrit que si le test passe la barre (AUC et concentration).
"""
import json
import sys
from datetime import date

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

import config as C
from signaux import DATA, charger, signaux, vendus

AUC_MIN, LIFT_MIN = 0.70, 2.0


def modele():
    # régularisation L2 par défaut, non réglée : rien n'a été ajusté sur le jeu de test
    return make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000))


TAILLE = ["taille", "maison", "copro"]


def mesures(y, p):
    n = max(1, round(len(y) * .1))
    top = np.argsort(-p, kind="stable")[:n]
    return {"n": len(y), "auc": roc_auc_score(y, p), "taux_moyen": y.mean(),
            "taux_top10": y[top].mean(), "lift": y[top].mean() / y.mean(),
            "part_des_ventes": y[top].sum() / y.sum()}


def dire(nom, m):
    print(f"{nom:<44} AUC {m['auc']:.3f} | top 10 % : {m['taux_top10']:.1%} "
          f"contre {m['taux_moyen']:.1%} (x{m['lift']:.1f}) | n={m['n']}")


def main():
    im, ev = charger()
    an = C.ANNEE_CIBLE
    x, _ = signaux(im, ev, f"{an}-01-01", "avant")
    y = vendus(im, ev, f"{an}-01-01", f"{an}-12-31")
    groupes = im.osm.values  # deux adresses d'un même bâtiment restent du même côté
    maisons = x.maison.values == 1
    a, b = next(GroupShuffleSplit(1, test_size=.5, random_state=an).split(x, y, groupes))
    m = modele().fit(x.iloc[a], y[a])
    p = m.predict_proba(x.iloc[b])[:, 1]
    r = {"annee_cible": an, "principal": mesures(y[b], p)}

    rng = np.random.default_rng(0)
    tirages = [rng.integers(0, len(b), len(b)) for _ in range(300)]
    r["auc_ic95"] = np.percentile([roc_auc_score(y[b][t], p[t]) for t in tirages], [2.5, 97.5]).tolist()
    r["brier"] = brier_score_loss(y[b], p)
    r["prevu_moyen"] = p.mean()
    col = ~maisons[b]
    r["hors_maisons"] = mesures(y[b][col], p[col])
    cop = x.copro.values[b] == 1  # test le plus exigeant : que des copropriétés confirmées
    r["coproprietes"] = mesures(y[b][cop], p[cop])
    r["taille_seule_coproprietes"] = mesures(y[b][cop], x.taille.values[b][cop])
    r["taille_seule"] = mesures(y[b], x.taille.values[b])
    r["taille_seule_hors_maisons"] = mesures(y[b][col], x.taille.values[b][col])
    r["ventes_passees_seules"] = mesures(y[b], x.ventes_36m.values[b])
    deciles = pd.qcut(pd.Series(p).rank(method="first"), 10, labels=False)
    r["deciles"] = [{"prevu": p[deciles == d].mean(), "observe": y[b][deciles == d].mean()}
                    for d in range(9, -1, -1)]

    print(f"Test {an} sur une moitié d'immeubles jamais vue")
    dire("Modèle complet", r["principal"])
    print(f"{'':<44} intervalle à 95 % : {r['auc_ic95'][0]:.3f} à {r['auc_ic95'][1]:.3f}")
    dire("Modèle, immeubles collectifs seulement", r["hors_maisons"])
    dire("Modèle, copropriétés confirmées", r["coproprietes"])
    dire("Repère : taille seule, copropriétés", r["taille_seule_coproprietes"])
    dire("Repère : taille seule", r["taille_seule"])
    dire("Repère : taille seule, collectifs", r["taille_seule_hors_maisons"])
    dire("Repère : ventes passées seules", r["ventes_passees_seules"])

    # Contrôle dans le temps : appris sur N-1, jugé sur le 1er semestre N (jamais utilisé)
    derniere = ev[ev.source == "dvf"].date.max()
    x2, _ = signaux(im, ev, f"{an + 1}-01-01", "avant")
    y2 = vendus(im, ev, f"{an + 1}-01-01", derniere)
    if y2.sum() > 50:
        r["temporel"] = mesures(y2[b], m.predict_proba(x2.iloc[b])[:, 1])
        r["temporel"]["fin"] = str(derniere.date())
        dire(f"Contrôle : ventes {an + 1} jusqu'au {derniere:%d/%m}", r["temporel"])

    r["poids"] = dict(zip(x.columns, m[-1].coef_[0]))
    r["frequence"] = {c: float((x[c] > 0).mean()) for c in x}
    # Chaque signal : taux de vente observé contre attendu pour la même taille
    t = modele().fit(x.iloc[a][TAILLE], y[a]).predict_proba(x.iloc[b][TAILLE])[:, 1]
    r["signaux"] = {}
    for c in x.columns:
        k = x[c].values[b] > 0
        if c != "taille" and k.any():
            r["signaux"][c] = {"n": int(k.sum()), "observe": y[b][k].mean(), "attendu": t[k].mean()}

    print("\nPoids appris (par écart-type) et part des immeubles concernés")
    for c, w in sorted(r["poids"].items(), key=lambda t: -abs(t[1])):
        print(f"  {c:<12} {w:+.2f}   {r['frequence'][c]:.1%}")
    print("\nSignal présent : ventes observées / attendues à taille égale (moitié de test)")
    for c, v in r["signaux"].items():
        print(f"  {c:<12} {v['observe']:.1%} / {v['attendu']:.1%}   n={v['n']}")
    print("\nDéciles (prévu / observé) : " +
          "  ".join(f"{d['prevu']:.0%}/{d['observe']:.0%}" for d in r["deciles"]))

    r["reussi"] = bool(r["principal"]["auc"] >= AUC_MIN and r["principal"]["lift"] >= LIFT_MIN)
    (DATA / "validation.json").write_text(json.dumps(r, indent=1, default=float))
    if not r["reussi"]:
        print(f"\nTEST INSUFFISANT (barre : AUC {AUC_MIN}, x{LIFT_MIN}). Aucun score écrit.")
        return 1
    print("\nTest réussi : score calculé.")

    # Modèle final : mêmes réglages, appris sur tous les immeubles, appliqué à aujourd'hui
    final = modele().fit(x, y)
    xa, logements = signaux(im, ev, date.today(), "actuel")
    s = final.predict_proba(xa)[:, 1]
    normale = modele().fit(x[TAILLE], y).predict_proba(xa[TAILLE])[:, 1]
    contrib = pd.DataFrame(final[0].transform(xa) * final[-1].coef_[0], columns=xa.columns, index=xa.index)
    out = im.copy()
    out["logements"], out["score"] = logements, s
    out["indice"] = s / normale  # 2 = deux fois un immeuble de même taille
    out["rang"] = out.score.rank(ascending=False, method="first").astype(int)
    # raisons : ce qui pousse le score vers le haut ET correspond à un signal présent
    out["raisons"] = [json.dumps([c for c, w in ligne.sort_values(ascending=False).items()
                                  if w > .02 and xa.at[i, c] > 0][:4])
                      for i, ligne in contrib.iterrows()]
    out.to_csv(DATA / "scores.csv", index=False)
    xa.to_csv(DATA / "signaux.csv")
    print(f"{len(out)} immeubles, score moyen {s.mean():.1%}, maximum {s.max():.1%}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
