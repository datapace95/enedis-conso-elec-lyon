import os

import altair as alt
import folium
import geopandas as gpd
import pandas as pd
import streamlit as st
import xyzservices.providers as xyz

# Cloud Storage by default; set the BUCKET variable to a local folder to work offline
BUCKET = os.getenv("BUCKET", "gs://enedis-conso-lyon-app")

st.set_page_config(page_title="Consommation électrique à Lyon", page_icon="⚡")

# Read the two tables prepared by the notebook
waterfall = pd.read_parquet(f"{BUCKET}/gold/waterfall.parquet")
iris = gpd.read_parquet(f"{BUCKET}/gold/iris.parquet")

st.title("Consommation électrique des logements à Lyon")
st.write(
    "Enedis publie la consommation annuelle des logements, adresse par adresse (adresse avec au moins 10 logements). "
    "Voici ce que ces données montrent pour Lyon en 2025."
)

# ---------- Part 1: waterfall ----------
st.header("1. Peut-on se fier aux adresses ?")
st.write("On vérifie que les adresses fournies par Enedis existent vraiment et qu'elles sont dans le bon quartier.")

total = waterfall["rows_to"].iloc[0]
used = waterfall["rows_to"].iloc[-1]
axis_start = int(used // 100 * 95) // 100 * 100  # the axis does not start at 0, otherwise the losses would be invisible

# Totals show the number of rows, the other bars show the rows lost
is_total = waterfall["rows_from"] == 0
waterfall["label"] = (waterfall["rows_to"] - waterfall["rows_from"]).map("{:,}".format).str.replace(",", " ")
waterfall["color"] = is_total.map({True: "#2a78d6", False: "#8a8984"})
waterfall["top"] = waterfall[["rows_from", "rows_to"]].max(axis=1)

base = alt.Chart(waterfall).encode(
    x=alt.X("step", sort=None, title=None, scale=alt.Scale(paddingInner=0.4),
            axis=alt.Axis(labelAngle=0, labelOverlap=False, labelExpr="split(datum.label, ' ')")),  # one word per line
    tooltip=[alt.Tooltip("step", title="Étape"), alt.Tooltip("label", title="Lignes")],
)
bars = base.mark_bar(clip=True).encode(
    y=alt.Y("rows_from", title=f"Nb adresses (l'axe commence à {axis_start:,})".replace(",", " "),
            scale=alt.Scale(domain=[axis_start, int(total) + 20]), axis=alt.Axis(format="d")),
    y2="rows_to",
    color=alt.Color("color", scale=None),
)
labels = base.mark_text(dy=-8, fontSize=14, color="#7d7c77").encode(y="top", text="label")
st.altair_chart(bars + labels)

share = f"{used / total * 100:.1f} %".replace(".", ",")
st.write(
    f"**{share} des adresses sont utilisables.** "
    "Chaque adresse a été cherchée dans la Base Adresse Nationale, puis placée sur la carte pour vérifier "
    "qu'elle se trouve bien dans le quartier déclaré par Enedis. "
    "La première cause de perte est un numéro de rue introuvable."
)

# ---------- Part 2: map ----------
st.header("2. Où consomme-t-on le plus ?")

lyon_avg = iris["total_mwh"].sum() / iris["homes"].sum()
lyon_text = f"{lyon_avg:.2f}".replace(".", ",")
st.write(
    f"Un logement consomme en moyenne **{lyon_text} MWh** d'électricité par an. "
    "Ce chiffre porte sur les immeubles d'au moins 10 logements, les seuls publiés par Enedis : "
    "ils regroupent environ 84 % des logements lyonnais."
)
st.write(
    "En rouge, les quartiers au-dessus de cette moyenne ; en bleu, ceux en dessous."
)

iris_map = folium.Map(location=[45.757, 4.84], zoom_start=12, tiles=xyz.Esri.WorldGrayCanvas)
iris.explore(
    m=iris_map,
    column="avg_mwh_per_home",
    cmap="RdBu_r",
    vmin=lyon_avg - 1,  # color scale centered on the Lyon average
    vmax=lyon_avg + 1,
    style_kwds={"color": "white", "weight": 1, "fillOpacity": 0.75},
    tooltip=["iris_name", "homes", "avg_mwh_per_home"],
    tooltip_kwds={"aliases": ["Quartier", "Logements", "MWh par logement"]},
    legend_kwds={"caption": "MWh par logement en 2025"},
)
st.iframe(iris_map.get_root().render(), height=550)

st.markdown("""
- **Plus bas (1 à 1,8 MWh)** : les quartiers de grands ensembles, comme Mermoz et États-Unis (8ᵉ) ou La Duchère (9ᵉ).
  Peut-être parce que le chauffage y est souvent collectif ou au gaz : il n'apparaît alors pas dans ces chiffres.
- **Plus haut (environ 3,2 MWh)** : le Vieux Lyon et une partie du 6ᵉ.
  Peut-être des logements plus anciens pour l'un, plus grands pour l'autre, ce qui serait bien sûr à vérifier.
- **La limite** : on ne voit que l'électricité. Un logement chauffé au gaz paraît peu consommateur, même s'il est mal isolé.
  Il faudrait croiser avec le mode de chauffage et la surface.
""")

st.caption(
    "**Méthode de calcul :** pour chaque quartier (IRIS), on additionne la consommation de toutes les adresses, "
    "puis on divise par leur nombre total de logements. "
    "Les IRIS sont les petits quartiers définis par l'INSEE."
)
st.caption(
    "**Sources :** Enedis (consommation annuelle résidentielle par adresse, adresses d'au moins 10 logements), "
    "Base Adresse Nationale (adresses, via le géocodage de l'IGN), INSEE et IGN (contours des quartiers IRIS), Esri (fond de carte)."
)
st.caption(
    "**Préparation des données :** récupérées par appels API, puis traitées en Python. "
    "Plus de détails dans le [README](https://github.com/datapace95/enedis-conso-elec-lyon) du projet."
)
