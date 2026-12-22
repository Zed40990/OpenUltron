"""French words for the "say yes first" checks.

The checks go by the name on a button, so on a French Windows or website an
English-only list let "Supprimer", "Envoyer" or "Payer" through without asking.
Accents are optional: buttons in capitals often drop them ("REDEMARRER").
The spoken yes and no are in languages/fr.json.
Fragments only: the modules that use them add the word boundaries and re.I.
"""

# Clicks that delete, send, buy, install, share or change something.
RISKY = (
    r"supprim(?:er|ez|e)|suppression|effac(?:er|ez|e)|retir(?:er|ez)|enlev(?:er|ez)|"
    r"vid(?:er|ez)|formater|d[ée]sinstall(?:er|ez)|install(?:er|ez)|"
    r"envoy(?:er|ez)|envoie|envoi|post(?:er|ez)|publi(?:er|ez)|partag(?:er|ez)|"
    r"soumettre|soumettez|valid(?:er|ez)|confirm(?:er|ez)|"
    r"achet(?:er|ez)|achat|pay(?:er|ez)|paiement|r[ée]gler|command(?:er|ez)|"
    r"(?:passer|finaliser|valider) (?:la|ma|votre) commande|r[ée]serv(?:er|ez)|"
    r"faire un don|s['’]abonner|abonnez-vous|se d[ée]sabonner|d[ée]sabonner|souscrire|"
    r"transf[ée]r(?:er|ez)|virer|virement|retrait|d[ée]pos(?:er|ez)|"
    r"r[ée]initialis(?:er|ez)|d[ée]connexion|d[ée]connect(?:er|ez)|"
    r"[ée]teindre|arr[êe]ter|red[ée]marrer|d[ée]sactiv(?:er|ez)|"
    r"autoris(?:er|ez)|accept(?:er|ez)|accorder|j['’]accepte"
)
# The browser's own Close shuts every tab; "Fermer le menu" is harmless.
CLOSE = r"fermer(?: l['’]onglet| la fen[êe]tre)?"

# Buttons that show that Enter in this app would send, post or buy.
OUTBOUND = (
    r"envoy(?:er|ez)|post(?:er|ez)|publi(?:er|ez)|soumettre|r[ée]pondre|tweeter|"
    r"comment(?:er|ez)|partag(?:er|ez)|achet(?:er|ez)|pay(?:er|ez)|command(?:er|ez)|"
    r"valid(?:er|ez)|transf[ée]r(?:er|ez)"
)
# Boxes where Enter only searches or opens an address.
SEARCH_BOX = r"recherch|adresse et|barre d['’]adresse|filtr"

# Fields Ultron never types into.
SECRET_FIELD = (
    r"mot de passe|\bmdp\b|code (?:secret|confidentiel|pin)|"
    r"code de (?:v[ée]rification|s[ée]curit[ée])|"
    r"cryptogramme|num[ée]ro de (?:la )?carte|carte bancaire"
)
