# Consommation électrique des logements à Lyon

Par curiosité pour les données publiques d'Enedis, j'ai découvert qu'on y trouve la consommation des logements, adresse par adresse (comprenant au moins 10 logements). J'ai voulu voir ce que ça donnait pour Lyon.

Ci-dessous, la carte de la consommation lyonnaise en 2025. Elle est disponible en version interactive dans une [app Streamlit](https://conso-elec-lyon.cloud.run/), avec une petite analyse des résultats.

![Consommation électrique moyenne par logement à Lyon en 2025](images/iris_map.png)

*En rouge, les quartiers au-dessus de la moyenne de Lyon ; en bleu, ceux en dessous.*

## Le parcours des données

1. **Récupérer.** Trois appels API : les consommations par adresse (Enedis), la position de chaque adresse (géocodage IGN) et le contour des quartiers IRIS (IGN).
2. **Nettoyer.** Conversion des types, et retrait des lignes dont le quartier est masqué par Enedis.
3. **Contrôler.** Avec geopandas, on vérifie que chaque adresse tombe dans le quartier déclaré par Enedis. On la garde si elle est trouvée au numéro exact, avec un score de géocodage d'au moins 0,5, et à 50 m au plus de ce quartier.
4. **Agréger.** Consommation totale ÷ nombre de logements, pour chaque quartier.
5. **Visualiser.** Une app Streamlit lit les tables finales et affiche un graphique et la carte. Elle est dans une image Docker, déployée sur Cloud Run.

Les données sont stockées en Parquet dans un bucket Cloud Storage, en trois couches :

| Couche | Contenu |
|---|---|
| `bronze` | les réponses des API |
| `silver` | les adresses géocodées, avec le résultat du contrôle |
| `gold` | les deux tables lues par l'app |

## Les fichiers

| Fichier | Rôle |
|---|---|
| `prepare_data.ipynb` | la récupération et le traitement des données |
| `app.py` | l'app Streamlit |
| `Dockerfile` | l'image de l'app |

## Sources

- [Enedis, consommation annuelle résidentielle par adresse](https://opendata.enedis.fr/datasets/consommation-annuelle-residentielle-par-adresse) (adresses d'au moins 10 logements)
- Base Adresse Nationale, via le [service de géocodage de l'IGN](https://cartes.gouv.fr/aide/fr/guides-utilisateur/utiliser-les-services-de-la-geoplateforme/geocodage/)
- Contours des IRIS : INSEE et IGN, via la Géoplateforme
- Fond de carte : Esri
