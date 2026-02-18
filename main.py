from pyscript import when
from pyscript import document
import matplotlib
matplotlib.use("AGG")
import matplotlib.pyplot as plt
import csv
import io, base64
import requests

def get_puuid(region, pseudo, api_key):
    api_url = "https://"+region+".api.riotgames.com/riot/account/v1/accounts/by-riot-id/"+pseudo+"?api_key="+api_key
    return requests.get(api_url).json()["puuid"]

def get_match_ids(region, puuid, api_key, start=0, count=20):
    api_url = "https://"+region+".api.riotgames.com/lol/match/v5/matches/by-puuid/"+puuid+"/ids?start="+str(start)+"&count="+str(count)+"&api_key="+api_key
    return requests.get(api_url).json()

def get_match_data(region, match_id, api_key):
    api_url = "https://"+region+".api.riotgames.com/lol/match/v5/matches/"+match_id+"?api_key="+api_key
    return requests.get(api_url).json()

def get_data_about(data, about):
    idx = data["metadata"]["participants"].index(about)
    return data["info"]["participants"][idx]

def creation_data(pseudo="kashuuuma#5682"):
    api_key = "RGAPI-4ee45aea-1e1a-4e80-872a-d801a5666fe6"
    region = "europe"
    pseudo = pseudo.replace("#", "/")
    data = {}
    puuid = get_puuid(region, pseudo, api_key)
    match_ids = get_match_ids(region, puuid, api_key)
    
    for ids in match_ids:
        match_data = get_match_data(region, ids, api_key)
        about = get_data_about(match_data, puuid)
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
            str((match_data["info"]["gameEndTimestamp"] - match_data["info"]["gameStartTimestamp"]) // 60000) + "min"
        ]
    with open("fichier.csv", "w") as f:
        writer = csv.writer(f)
        writer.writerow(["Type", "Win", "Perso", "Kills", "Morts", "Assistes", "Roles", "Dégats", "CS", "Duree Game"])
        for v in data.values():
            writer.writerow(v)

def lire_csv():
    with open("fichier.csv", "r") as f:
        reader = csv.DictReader(f, delimiter=",")
        data = {}
        for row in reader:
            for k, v in row.items():
                data.setdefault(k, []).append(v)
    return data

def fig_to_img(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", facecolor=fig.get_facecolor())
    buf.seek(0)
    b64 = base64.b64encode(buf.read()).decode("utf-8")
    plt.close(fig)
    return f'<img src="data:image/png;base64,{b64}" class="img-fluid rounded" />'

def set_loading():
    output = document.querySelector("#output")
    output.innerHTML = '<div class="text-center text-secondary py-4"><div class="spinner-border spinner-border-sm me-2"></div>Chargement...</div>'

def kill_par_games(data):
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
    document.querySelector("#output").innerHTML = fig_to_img(fig)

def winrate(data):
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
    document.querySelector("#output").innerHTML = fig_to_img(fig)


def affiche_champion(data):
    document.querySelector("#output").innerHTML = f"<div id='champion'></div>"
    for val in range(len(data)):
        document.querySelector("#champion").innerHTML += f"<div class='d-flex justify-content-around text-center align-items-center {'bg-success' if data['Win'][val]=='True' else 'bg-danger'} p-3 m-3 '>\
                                                                <img src='https://ddragon.leagueoflegends.com/cdn/14.3.1/img/champion/{data['Perso'][val]}.png' class='img-fluid rounded' />\
                                                                <p>{data['Kills'][val]+'/'+data['Morts'][val]+'/'+data['Assistes'][val]+' | '+str(round(((int(data['Kills'][val])+int(data['Assistes'][val]))/int(data['Morts'][val])),2))}</p>\
                                                            </div>"

# ── Bouton : charger les données du joueur ──
@when("click", "#chercher")
def on_chercher(event):
    pseudo = document.querySelector("#pseudo").value.strip() or "kashuuuma#5682"
    set_loading()
    creation_data(pseudo)
    # Active les boutons d'analyse une fois les données chargées
    document.querySelector("#btn-kda").removeAttribute("disabled")
    document.querySelector("#btn-winrate").removeAttribute("disabled")
    document.querySelector("#btn-lastgames").removeAttribute("disabled")
    document.querySelector("#output").innerHTML = '<div class="text-center text-success py-3"><i class="bi bi-check-circle-fill me-2"></i>Données chargées — choisissez une analyse.</div>'
    
# ── Bouton : KDA ──
@when("click", "#btn-kda")
def on_kda(event):
    data = lire_csv()
    kill_par_games(data)

# ── Bouton : Winrate ──
@when("click", "#btn-winrate")
def on_winrate(event):
    data = lire_csv()
    winrate(data)


@when("click", "#btn-lastgames")
def on_lastgames(event):
    data = lire_csv()
    affiche_champion(data)