# Legrand Green'up Home pour Home Assistant

Intégration **en lecture seule** de la borne de recharge Legrand Green'up Home, via le compte Netatmo utilisé par l'application Home + Control. Elle s'installe à côté de l'intégration Netatmo officielle, sans la modifier.

> **État : version 0.1.2.** Les unités et les codes d'état ont été relevés sur une vraie borne (firmware 94) pendant une charge forcée puis une charge de nuit complète. Les champs viennent de [pyatmo](https://github.com/jabesq-org/pyatmo).

## Installation

Il faut Home Assistant 2026.10 ou plus récent.

1. Copier le dossier `custom_components/greenup_home` dans `/config/custom_components/`.
2. Redémarrer Home Assistant.

Si le dépôt est public, il peut aussi être ajouté comme dépôt personnalisé (type « intégration ») dans le Marketplace (ex-HACS).

## Configuration

1. Sur [dev.netatmo.com](https://dev.netatmo.com/apps), créer une application avec le compte utilisé dans Home + Control.
2. Indiquer `https://my.home-assistant.io/redirect/oauth` comme URI de redirection.
3. Dans Home Assistant : **Paramètres → Appareils et services → Ajouter une intégration → Legrand Green'up Home**.
4. Saisir le client ID et le client secret, puis se connecter à Netatmo et accepter l'accès.

L'intégration n'est créée que si une borne est visible. Sinon, le message indique la cause :

| Message | Signification |
|---|---|
| Autorisation `read_boreal` non accordée | Netatmo n'a pas donné l'accès aux bornes à l'application |
| Aucune borne | La connexion fonctionne, mais le compte ne contient pas de module `NLEVSE` |

## Entités

| Entité | Remarque |
|---|---|
| État | disponible, en attente, en charge, en charge (dérogation), terminée |
| Code d'état (brut) | diagnostic : 0 disponible, 1 en attente des heures prévues, 2 la voiture ne consomme plus, 3 en charge, 4 en charge avec dérogation |
| Puissance | W |
| Énergie de la charge | kWh, cumulée depuis le branchement, remise à zéro au débranchement |
| Durée de la charge | minutes, cumulées depuis le branchement |
| Code d'erreur | diagnostic |
| En charge | binaire |
| Connectivité | borne joignable par le cloud |
| Liaison Linky (TIC) | diagnostic |
| Liaison RS485, signal Wi-Fi (brut) | diagnostic, désactivées par défaut |

Les valeurs sont lues toutes les 60 secondes. Une valeur que la borne n'envoie pas reste « inconnue ».

## Limites

- Aucune commande : pas de démarrage, d'arrêt ni de réglage de la charge.
- Une connexion Internet est nécessaire.

En cas de valeur étrange, télécharger les diagnostics depuis la page de l'intégration : ils contiennent les données brutes, sans jetons ni identifiants.

## Développement

```sh
uv venv --python 3.14 .venv
uv pip install --python .venv/bin/python pytest-homeassistant-custom-component ruff
.venv/bin/python -m pytest
```

Si les tests échouent sur `habluetooth`, installer la version indiquée dans le `package_constraints.txt` de la version de Home Assistant installée.
