"""French buttons, fields and answers go through the "say yes first" checks."""

import sys
from unittest.mock import MagicMock

import pytest

from tests.test_desktop_risky_keys import d
from ultron.server import browser_control as b
from ultron.server import ultron_brain as brain

RISKY = """Supprimer|SUPPRIMER|Supprimer définitivement|Effacer|Vider la corbeille
Envoyer|Envoyer le message|Publier|Poster|Partager|Valider|Confirmer|Soumettre
Acheter|Acheter maintenant|Payer|Payer 12,99 €|Procéder au paiement|Commander
Passer la commande|Réserver|S'abonner|S’abonner|Transférer|Effectuer un virement
Installer|Désinstaller|DESINSTALLER|Réinitialiser|Redémarrer|REDEMARRER|Arrêter
Éteindre|Se déconnecter|Déconnexion|Désactiver|Autoriser|Accepter|J'accepte"""
SAFE = """Accueil|Rechercher|Paramètres|Suivant|Précédent|Mes commandes|Lecture|Pause
Nouveau document|Fermer le menu|Télécharger|Annuler|Afficher plus|Boîte de réception"""


def _split(s):
    return [x for line in s.splitlines() for x in line.split("|")]


@pytest.mark.parametrize("name", _split(RISKY))
def test_risky_french_buttons_ask(name):
    assert d._RISKY.search(name) and b._RISKY_CLICK.search(name)


@pytest.mark.parametrize("name", _split(SAFE))
def test_harmless_french_buttons_do_not_ask(name):
    assert not d._RISKY.search(name) and not b._RISKY_CLICK.search(name)


def test_close_and_enter():
    assert d._RISKY.search("Fermer") and d._RISKY.search("Fermer l’onglet")
    assert d._OUTBOUND.search("Envoyer") and d._OUTBOUND.search("Répondre")
    assert d._SEARCH_BOX.search("Rechercher sur le Web")
    assert not d._SEARCH_BOX.search("Écrire un message")
    assert not d._SEARCH_BOX.search("Adresse e-mail")


@pytest.mark.parametrize("tool", [b.run, d.run])
@pytest.mark.parametrize(
    "field", ["Mot de passe", "Code secret", "Numéro de carte", "Cryptogramme"]
)
def test_secret_fields_refused(tool, field, monkeypatch):
    monkeypatch.setitem(sys.modules, "uiautomation", MagicMock())
    monkeypatch.setattr(d, "_window", lambda app: object())
    name = "browser_type" if tool is b.run else "desktop_type"
    assert "don't type passwords" in tool(name, {"field": field, "text": "x"}, "")


def test_browser_click_asks_in_french():
    got = b.run("browser_click", {"text": "Supprimer"}, "")
    assert got["action"] == "browser_click" and "Say yes" in got["confirm"]


@pytest.mark.parametrize(
    "said",
    ["Oui", "oui, envoie le mail", "Oui, vas-y, envoie-le.", "D’accord Ultron",
     "Vas-y, s'il te plaît", "je confirme", "Oui oui"],
)  # fmt: skip
def test_french_yes(said):
    assert brain._YES.match(said) and not brain._NO.match(said)


@pytest.mark.parametrize(
    "said",
    ["oui mais attends", "oui, change l'objet", "oui non", "envoie-le à Paul",
     "ouistiti", "oui, supprime", "confirme-moi l'heure", "d'accord pas maintenant"],
)  # fmt: skip
def test_not_a_french_yes(said):
    assert not brain._YES.match(said)
    assert not brain._restates(said, "I'm about to click “Supprimer”. Say yes.")


@pytest.mark.parametrize(
    "said", ["Non", "non merci", "Annule", "arrête", "surtout pas"]
)
def test_french_no(said):
    assert brain._NO.match(said) and not brain._YES.match(said)
