from pyscript import when
from pyscript import document
import matplotlib
matplotlib.use("AGG")
import matplotlib.pyplot as plt
import csv
import io, base64
import requests

# ════════════════════════════════════════════════
# FONCTIONS API RIOT
# ════════════════════════════════════════════════

def get_puuid(region: str, pseudo: str, api_key: str) -> str:
    """
    Récupère le PUUID (identifiant unique Riot) d'un joueur via son pseudo et tag.

    Paramètres
    ----------
    region : str
        Région du serveur Riot (ex: "europe", "americas", "asia").
    pseudo : str
        Pseudo du joueur au format "nom/tag" (le # doit avoir été remplacé par /).
    api_key : str
        Clé d'API Riot Games.

    Retour
    ------
    str
        Le PUUID du joueur.

    Exemple
    -------
    >>> get_puuid("europe", "kashuuuma/5682", "RGAPI-xxx")
    "abc123def456..."
    """
    api_url = "https://"+region+".api.riotgames.com/riot/account/v1/accounts/by-riot-id/"+pseudo+"?api_key="+api_key
    return requests.get(api_url).json()["puuid"]


def get_match_ids(region: str, puuid: str, api_key: str, start: int = 0, count: int = 20) -> list[str]:
    """
    Récupère la liste des IDs des dernières parties d'un joueur.

    Paramètres
    ----------
    region : str
        Région du serveur Riot (ex: "europe").
    puuid : str
        PUUID du joueur.
    api_key : str
        Clé d'API Riot Games.
    start : int, optionnel
        Index de départ dans l'historique (défaut : 0).
    count : int, optionnel
        Nombre de parties à récupérer (défaut : 20, max : 100).

    Retour
    ------
    list[str]
        Liste des identifiants de match (ex: ["EUW1_7707070017", ...]).

    Exemple
    -------
    >>> get_match_ids("europe", "abc123...", "RGAPI-xxx")
    ["EUW1_7707070017", "EUW1_7707021261", ...]
    """
    api_url = "https://"+region+".api.riotgames.com/lol/match/v5/matches/by-puuid/"+puuid+"/ids?start="+str(start)+"&count="+str(count)+"&api_key="+api_key
    return requests.get(api_url).json()


def get_match_data(region: str, match_id: str, api_key: str) -> dict:
    """
    Récupère les données complètes d'une partie.

    Paramètres
    ----------
    region : str
        Région du serveur Riot (ex: "europe").
    match_id : str
        Identifiant unique de la partie (ex: "EUW1_7707070017").
    api_key : str
        Clé d'API Riot Games.

    Retour
    ------
    dict
        Dictionnaire JSON complet de la partie (metadata + info + participants).
    """
    api_url = "https://"+region+".api.riotgames.com/lol/match/v5/matches/"+match_id+"?api_key="+api_key
    return requests.get(api_url).json()


def get_data_about(data: dict, about: str) -> dict:
    """
    Extrait les données d'un joueur spécifique dans les données d'une partie.

    Paramètres
    ----------
    data : dict
        Données complètes de la partie (retour de get_match_data).
    about : str
        PUUID du joueur dont on veut les données.

    Retour
    ------
    dict
        Dictionnaire des stats du joueur dans cette partie
        (kills, deaths, champion, dégâts, etc.).

    Exemple
    -------
    >>> get_data_about(match_data, "abc123...")
    {"championName": "Sylas", "kills": 9, "deaths": 5, ...}
    """
    # On cherche la position du joueur dans la liste des participants
    idx = data["metadata"]["participants"].index(about)
    # On retourne ses stats à la même position dans info/participants
    return data["info"]["participants"][idx]


# ════════════════════════════════════════════════
# COLLECTE ET STOCKAGE DES DONNÉES
# ════════════════════════════════════════════════

def creation_data(pseudo: str = "kashuuuma#5682") -> None:
    """
    Récupère les 20 dernières parties d'un joueur via l'API Riot
    et les sauvegarde dans fichier.csv.

    Paramètres
    ----------
    pseudo : str, optionnel
        Pseudo Riot du joueur au format "nom#tag" (défaut : "kashuuuma#5682").

    Retour
    ------
    None
        Écrit directement dans fichier.csv, ne retourne rien.

    Exemple
    -------
    >>> creation_data("Faker#KR1")
    # Crée fichier.csv avec les 20 dernières parties de Faker
    """
    api_key = "RGAPI-4ee45aea-1e1a-4e80-872a-d801a5666fe6"
    region = "europe"
    # L'API Riot attend le format "nom/tag" et non "nom#tag"
    pseudo = pseudo.replace("#", "/")
    data = {}

    puuid = get_puuid(region, pseudo, api_key)
    match_ids = get_match_ids(region, puuid, api_key)

    for ids in match_ids:
        match_data = get_match_data(region, ids, api_key)
        about = get_data_about(match_data, puuid)
        # On stocke uniquement les colonnes utiles pour l'analyse
        items = [
            about["item0"],
            about["item1"],
            about["item2"],
            about["item3"],
            about["item4"],
            about["item5"],
            about["item6"]
        ]

        data[ids] = [
            match_data["info"]["gameId"],
            about["win"],
            about["championName"],
            about["kills"],
            about["deaths"],
            about["assists"],
            about["lane"],
            about["totalDamageDealtToChampions"],
            about["totalMinionsKilled"] + about["totalAllyJungleMinionsKilled"],
            str((match_data["info"]["gameEndTimestamp"] - match_data["info"]["gameStartTimestamp"]) // 60000) + "min",
            *items
        ]

    # Écriture du CSV avec en-têtes
    with open("fichier.csv", "w") as f:
        writer = csv.writer(f)
        writer.writerow(["Type", "Win", "Perso", "Kills", "Morts", "Assistes", "Roles", "Dégats", "CS", "Duree Game","Item0", "Item1", "Item2", "Item3", "Item4", "Item5", "Item6"])
        for v in data.values():
            writer.writerow(v)


def lire_csv() -> dict[str, list]:
    """
    Lit fichier.csv et retourne son contenu sous forme de dictionnaire.

    Retour
    ------
    dict[str, list]
        Dictionnaire dont les clés sont les noms de colonnes et les valeurs
        sont des listes contenant toutes les entrées de cette colonne.

    Exemple
    -------
    >>> lire_csv()
    {
        "Perso":  ["Sylas", "Rakan", ...],
        "Kills":  ["9", "3", ...],
        "Win":    ["True", "False", ...],
        ...
    }

    Notes
    -----
    Toutes les valeurs sont des strings (comportement natif de csv.DictReader).
    Penser à convertir en int/float avant tout calcul numérique.
    """
    with open("fichier.csv", "r") as f:
        reader = csv.DictReader(f, delimiter=",")
        data = {}
        for row in reader:
            for k, v in row.items():
                data.setdefault(k, []).append(v)
    return data


# ════════════════════════════════════════════════
# UTILITAIRES D'AFFICHAGE
# ════════════════════════════════════════════════

def fig_to_img(fig) -> str:
    """
    Convertit une figure matplotlib en balise HTML <img> encodée en base64.
    Nécessaire car PyScript dans le navigateur ne peut pas afficher
    de fenêtre native matplotlib (pas de backend graphique disponible).

    Paramètres
    ----------
    fig : matplotlib.figure.Figure
        Figure matplotlib à convertir.

    Retour
    ------
    str
        Balise HTML <img> avec l'image encodée en base64 prête à injecter dans le DOM.

    Exemple
    -------
    >>> fig, ax = plt.subplots()
    >>> ax.plot([1, 2, 3])
    >>> html = fig_to_img(fig)
    >>> # html == '<img src="data:image/png;base64,iVBOR..." class="img-fluid rounded" />'
    """
    buf = io.BytesIO()
    # Sauvegarde dans un buffer mémoire plutôt que sur disque
    fig.savefig(buf, format="png", bbox_inches="tight", facecolor=fig.get_facecolor())
    buf.seek(0)
    b64 = base64.b64encode(buf.read()).decode("utf-8")
    # Libère la mémoire matplotlib
    plt.close(fig)
    return f'<img src="data:image/png;base64,{b64}" class="img-fluid rounded" />'


def set_loading() -> None:
    """
    Affiche un spinner Bootstrap dans #output pendant le chargement des données API.

    Retour
    ------
    None
        Modifie directement le DOM, ne retourne rien.
    """
    output = document.querySelector("#output")
    output.innerHTML = '<div class="text-center text-secondary py-4"><div class="spinner-border spinner-border-sm me-2"></div>Chargement...</div>'


# ════════════════════════════════════════════════
# FONCTIONS DE VISUALISATION
# ════════════════════════════════════════════════

def kill_par_games(data: dict[str, list]) -> None:
    """
    Affiche un nuage de points (scatter plot) Kills vs Morts
    pour visualiser le ratio offensif/défensif du joueur.

    Paramètres
    ----------
    data : dict[str, list]
        Données lues depuis fichier.csv via lire_csv().
        Doit contenir les clés "Kills" et "Morts" (valeurs en string).

    Retour
    ------
    None
        Injecte l'image dans #output, ne retourne rien.

    Exemple
    -------
    >>> data = lire_csv()
    >>> kill_par_games(data)
    # Affiche le scatter plot dans #output
    """
    # Conversion string → int nécessaire car lire_csv() retourne tout en str
    kills = [int(x) for x in data["Kills"]]
    morts = [int(x) for x in data["Morts"]]

    fig, ax = plt.subplots(facecolor="#313338")
    ax.set_facecolor("#2b2d31")
    ax.scatter(morts, kills, color="#5865f2", alpha=0.85, edgecolors="#7289da", linewidths=0.6, s=70)
    ax.set_title("Kills vs Morts", color="white", fontsize=13, pad=10)
    ax.set_xlabel("Morts", color="#b0b3b8")
    ax.set_ylabel("Kills", color="#b0b3b8")
    ax.tick_params(colors="#b0b3b8")
    for spine in ax.spines.values():
        spine.set_edgecolor("#4f545c")

    document.querySelector("#output").innerHTML = "<div class='d-flex align-items-center justify-content-center' id='kda'></div>"
    document.querySelector("#kda").innerHTML = fig_to_img(fig)


def winrate(data: dict[str, list]) -> None:
    """
    Affiche un camembert (pie chart) du winrate du joueur
    sur ses 20 dernières parties.

    Paramètres
    ----------
    data : dict[str, list]
        Données lues depuis fichier.csv via lire_csv().
        Doit contenir la clé "Win" (valeurs "True" ou "False" en string).

    Retour
    ------
    None
        Injecte l'image dans #output, ne retourne rien.

    Exemple
    -------
    >>> data = lire_csv()
    >>> winrate(data)
    # Affiche le camembert dans #output
    """
    # Comparaison en string car lire_csv() ne convertit pas les booléens
    win = sum(1 for val in data["Win"] if val == "True")

    fig, ax = plt.subplots(facecolor="#313338")
    ax.pie(
        [win, len(data["Win"]) - win],
        labels=["Victoires", "Défaites"],
        colors=["#57f287", "#ed4245"],
        autopct="%1.0f%%",
        textprops={"color": "white"}
    )
    ax.set_title("Winrate", color="white")
    document.querySelector("#output").innerHTML = "<div class='d-flex align-items-center justify-content-center' id='Winrate'></div>"
    document.querySelector("#Winrate").innerHTML = fig_to_img(fig)


def affiche_champion(data: dict[str, list]) -> None:
    """
    Affiche la liste des dernières parties sous forme de cards HTML Bootstrap,
    avec l'image du champion, le résultat (victoire/défaite) et le KDA.

    Paramètres
    ----------
    data : dict[str, list]
        Données lues depuis fichier.csv via lire_csv().
        Doit contenir : "Win", "Perso", "Kills", "Morts", "Assistes".

    Retour
    ------
    None
        Injecte le HTML directement dans #output, ne retourne rien.

    Notes
    -----
    Les images champions sont récupérées depuis le CDN Data Dragon de Riot
    en version 14.3.1. Si un champion a un nom avec une majuscule spéciale
    (ex: "Nunu & Willump" → "Nunu"), l'URL peut échouer.
    Le KDA est calculé comme (kills + assists) / deaths, arrondi à 2 décimales.

    Exemple
    -------
    >>> data = lire_csv()
    >>> affiche_champion(data)
    # Affiche les cards dans #output
    """
    req = "https://ddragon.leagueoflegends.com/api/versions.json"
    version = requests.get(req).json()[0]

    document.querySelector("#output").innerHTML = "<div id='champion'></div>"

    for val in range(len(data["Perso"])):

        # --- Calcul KDA ---
        kills = int(data["Kills"][val])
        deaths = int(data["Morts"][val])
        assists = int(data["Assistes"][val])

        kda = round((kills + assists) / (1 if deaths == 0 else deaths), 2)
        kda_str = f"{kills}/{deaths}/{assists} | {kda}"

        # --- Couleur victoire / défaite ---
        bg = "bg-success" if data["Win"][val] == "True" else "bg-danger"

        # --- Bloc principal ---
        document.querySelector("#champion").innerHTML += (
            f"<div class='d-flex justify-content-around text-center align-items-center {bg} p-3 m-3'>"
            f"  <img src='https://ddragon.leagueoflegends.com/cdn/{version}/img/champion/{data['Perso'][val]}.png' "
            f"       class='img-fluid rounded' style='width:80px;'>"
            f"  <p class='m-0'>{kda_str}</p>"
            f"  <div class='d-flex flex-wrap justify-content-center' id='game_{val}'></div>"
            f"</div>"
        )

        # --- Items ---
        for x in range(7):  # 0 à 6 (inclut trinket)
            item_id = data[f"Item{x}"][val]

            if item_id != "0":  # évite les slots vides
                document.querySelector(f"#game_{val}").innerHTML += (
                    f"<img src='https://ddragon.leagueoflegends.com/cdn/{version}/img/item/{item_id}.png' "
                    f"     alt='item {x}' "
                    f"     style='width:40px; margin:2px;'>"
                )
            else : 
                document.querySelector(f"#game_{val}").innerHTML += (
                    "<div style='width:40px;height:40px;margin:2px;"
                    "background-color:#222;border:1px solid #555;border-radius:4px;'></div>"
                )


# ════════════════════════════════════════════════
# GESTIONNAIRES D'ÉVÉNEMENTS (boutons HTML)
# ════════════════════════════════════════════════

@when("click", "#chercher")
def on_chercher(event) -> None:
    """
    Déclenché au clic sur #chercher.
    Récupère le pseudo saisi, appelle l'API Riot, génère fichier.csv,
    puis débloque les boutons d'analyse.
    """
    pseudo = document.querySelector("#pseudo").value.strip() or "kashuuuma#5682"
    set_loading()
    creation_data(pseudo)

    # Déblocage des boutons une fois le CSV généré
    document.querySelector("#btn-kda").removeAttribute("disabled")
    document.querySelector("#btn-winrate").removeAttribute("disabled")
    document.querySelector("#btn-lastgames").removeAttribute("disabled")

    document.querySelector("#output").innerHTML = (
        '<div class="text-center text-success py-3">'
        '<i class="bi bi-check-circle-fill me-2"></i>'
        'Données chargées — choisissez une analyse.</div>'
    )


@when("click", "#btn-kda")
def on_kda(event) -> None:
    """
    Déclenché au clic sur #btn-kda.
    Lit le CSV et affiche le scatter plot Kills vs Morts.
    """
    data = lire_csv()
    kill_par_games(data)


@when("click", "#btn-winrate")
def on_winrate(event) -> None:
    """
    Déclenché au clic sur #btn-winrate.
    Lit le CSV et affiche le camembert de winrate.
    """
    data = lire_csv()
    winrate(data)


@when("click", "#btn-lastgames")
def on_lastgames(event) -> None:
    """
    Déclenché au clic sur #btn-lastgames.
    Lit le CSV et affiche les cards des dernières parties.
    """
    data = lire_csv()
    affiche_champion(data)