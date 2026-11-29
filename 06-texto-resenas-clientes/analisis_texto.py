"""
¿Por qué los clientes no recomiendan un producto? Análisis de 22 mil reseñas
de una tienda de ropa en línea.

1. Clasificador que detecta reseñas de clientes que NO recomiendan (para priorizar).
2. Temas de queja: qué problemas aparecen más en reseñas negativas que en positivas.

Ejecutar desde la raíz del repositorio:
    python 06-texto-resenas-clientes/analisis_texto.py
"""
from pathlib import Path
import json
import re
import sys

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, classification_report, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
import estilo  # noqa: E402

estilo.aplicar()
FIG = AQUI / "figuras"
FIG.mkdir(exist_ok=True)
SEMILLA = 42

df = pd.read_csv(AQUI / "datos" / "resenas.csv", index_col=0)
n0 = len(df)
df = df.dropna(subset=["Review Text"]).copy()
df["texto"] = (df["Title"].fillna("") + ". " + df["Review Text"]).str.strip(". ")
df["no_recomienda"] = 1 - df["Recommended IND"]
print(f"Reseñas: {n0:,} -> {len(df):,} con texto | no recomienda: {df['no_recomienda'].mean():.1%}")

# 1. Clasificador ---------------------------------------------------------------
X_ent, X_tst, y_ent, y_tst = train_test_split(df["texto"], df["no_recomienda"], test_size=0.25,
                                              stratify=df["no_recomienda"], random_state=SEMILLA)
modelo = Pipeline([
    ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=3, max_df=0.9, sublinear_tf=True)),
    ("clf", LogisticRegression(max_iter=3000, C=4, class_weight="balanced")),
])
modelo.fit(X_ent, y_ent)
p = modelo.predict_proba(X_tst)[:, 1]
auc, ap = roc_auc_score(y_tst, p), average_precision_score(y_tst, p)
reporte = classification_report(y_tst, (p >= 0.5).astype(int), output_dict=True)
print(f"AUC {auc:.3f} | AP {ap:.3f} | recall clase 'no recomienda' {reporte['1']['recall']:.2f} | "
      f"precisión {reporte['1']['precision']:.2f}")

# Priorización: revisar el 20% con mayor probabilidad
orden = np.argsort(-p)
k = int(0.2 * len(p))
captura20 = y_tst.to_numpy()[orden][:k].sum() / y_tst.sum()

# Palabras que más empujan hacia "no recomienda" y hacia "recomienda"
vocab = modelo.named_steps["tfidf"].get_feature_names_out()
coef = modelo.named_steps["clf"].coef_[0]
neg_terms = [vocab[i] for i in np.argsort(-coef)[:15]]
pos_terms = [vocab[i] for i in np.argsort(coef)[:15]]

# 2. Temas de queja con diccionario interpretable --------------------------------
TEMAS = {
    "Talla y calce": r"\b(?:size|sizing|small|large|tight|loose|runs|fit|fits|petite|xs)\b",
    "Calidad de la tela": r"\b(?:quality|fabric|material|thin|cheap|itchy|scratchy|see[- ]through|sheer|pilling|poor)\b",
    "No se parece a la foto": r"\b(?:picture|photo|pictured|model|online|in person|looks nothing)\b",
    "Corte poco favorecedor": r"\b(?:boxy|unflattering|shapeless|frumpy|tent|maternity|cropped|baggy)\b",
    "Color": r"\b(?:color|colors|colour|faded|dye)\b",
    "Precio": r"\b(?:price|expensive|overpriced|worth|money|cost)\b",
    "Lavado y durabilidad": r"\b(?:wash|washed|washing|shrank|shrunk|hole|holes|tear|ripped|fell apart)\b",
}
texto_min = df["texto"].str.lower()
for tema, patron in TEMAS.items():
    df[tema] = texto_min.str.contains(patron, regex=True)
neg, pos = df[df["Rating"] <= 2], df[df["Rating"] >= 4]
temas = pd.DataFrame({
    "en_negativas_pct": neg[list(TEMAS)].mean() * 100,
    "en_positivas_pct": pos[list(TEMAS)].mean() * 100,
})
temas["veces_mas_en_negativas"] = temas["en_negativas_pct"] / temas["en_positivas_pct"]
temas = temas.sort_values("en_negativas_pct", ascending=False)
temas.round(2).to_csv(AQUI / "temas_de_queja.csv")
print(temas.round(1).to_string())

por_depto = (neg.groupby("Department Name")[list(TEMAS)].mean() * 100).round(1)
por_depto = por_depto.loc[neg["Department Name"].value_counts().index[:5]]
por_depto.to_csv(AQUI / "temas_por_departamento.csv")

# Figuras ------------------------------------------------------------------------
t = temas.iloc[::-1]
fig, ax = plt.subplots(figsize=(7.5, 4))
y_ = np.arange(len(t))
ax.barh(y_ + 0.19, t["en_negativas_pct"], height=0.36, color=estilo.NARANJA, label="Reseñas negativas (1–2 ★)")
ax.barh(y_ - 0.19, t["en_positivas_pct"], height=0.36, color=estilo.AZUL, label="Reseñas positivas (4–5 ★)")
ax.set_yticks(y_, t.index)
ax.set(xlabel="% de reseñas que mencionan el tema",
       title="Todos hablan de talla; las negativas destacan por corte y durabilidad")
ax.legend(loc="lower right")
ax.grid(axis="y", visible=False)
fig.savefig(FIG / "temas_de_queja.png")
plt.close(fig)

fig, ax = plt.subplots(figsize=(7.5, 3.4))
im = ax.imshow(por_depto.values, cmap="Blues", aspect="auto")
cortos = {"Talla y calce": "Talla", "Calidad de la tela": "Tela", "No se parece a la foto": "Distinto\na la foto",
          "Corte poco favorecedor": "Corte", "Color": "Color", "Precio": "Precio", "Lavado y durabilidad": "Durabilidad"}
ax.set_xticks(range(len(TEMAS)), [cortos[c] for c in por_depto.columns], fontsize=9)
ax.set_yticks(range(len(por_depto)), por_depto.index)
for i in range(por_depto.shape[0]):
    for j in range(por_depto.shape[1]):
        v = por_depto.values[i, j]
        ax.text(j, i, f"{v:.0f}%", ha="center", va="center", fontsize=8.5,
                color="white" if v > por_depto.values.max() * 0.6 else estilo.TEXTO)
ax.grid(False)
ax.set_title("Qué se reclama en cada departamento (% de reseñas negativas)")
fig.savefig(FIG / "temas_por_departamento.png")
plt.close(fig)

resumen = {
    "resenas_con_texto": int(len(df)), "pct_no_recomienda": round(float(df["no_recomienda"].mean()), 3),
    "auc": round(float(auc), 3), "ap": round(float(ap), 3),
    "recall_no_recomienda": round(float(reporte["1"]["recall"]), 3),
    "precision_no_recomienda": round(float(reporte["1"]["precision"]), 3),
    "captura_top20": round(float(captura20), 3),
    "terminos_no_recomienda": neg_terms, "terminos_recomienda": pos_terms,
    "temas": temas.round(1).to_dict(orient="index"),
}
(AQUI / "resumen.json").write_text(json.dumps(resumen, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps({k: v for k, v in resumen.items() if k != "temas"}, indent=2, ensure_ascii=False))
