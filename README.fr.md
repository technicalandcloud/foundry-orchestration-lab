# Lab : les 5 patterns d'orchestration multi-agents avec Microsoft Foundry

[🇬🇧 English](README.md) · 🇫🇷 Français

Un même scénario, **un assistant RH**, construit cinq fois avec les cinq patterns
d'orchestration de [Microsoft Agent Framework](https://github.com/microsoft/agent-framework) :
séquentiel, concurrent, group chat, handoff et Magentic.

- ✅ **Builders officiels** d'Agent Framework 1.x (`SequentialBuilder`, `ConcurrentBuilder`, `GroupChatBuilder`, `HandoffBuilder`, `MagenticBuilder`), versions épinglées.
- ✅ **Démarrage en 30 secondes, sans clé ni coût** grâce au mode `demo`.
- ✅ **Bilingue** : tout ce que le lab affiche (agents, données, console, page web) existe en français et en anglais.
- ✅ **Une page web pédagogique** qui montre en direct qui décide quel agent parle.
- ✅ **3 fournisseurs** : une démo hors ligne (gratuite), Ollama (un vrai modèle sur votre machine, gratuit) et Microsoft Foundry (dans Azure, paiement au token).
- ✅ **Vrais outils** : les agents lisent des données RH locales (fiches, soldes, politiques), rien n'est inventé.
- ✅ **Testé en CI** chaque semaine, pour détecter tôt une casse liée à une nouvelle version du framework.

> L'entreprise « Néolia » et toutes ses données sont fictives.

## Les 5 patterns en un coup d'œil

| # | Pattern | Qui décide qui parle ? | Le scénario RH | Commande |
|---|---|---|---|---|
| 1 | **Séquentiel** | Le développeur, à l'avance | Analyste → rédacteur → relecteur : l'e-mail de bienvenue d'une nouvelle recrue | `sequential` |
| 2 | **Concurrent** | Personne : tous en parallèle, puis synthèse | Juriste, manager et référent QVT évaluent une demande de télétravail | `concurrent` |
| 3 | **Group chat** | Un orchestrateur central | Rédacteur ⇄ relecteur sur une offre d'emploi, jusqu'à « APPROUVÉ » | `group-chat` |
| 4 | **Handoff** | L'agent actif lui-même | L'accueil RH transfère au service congés, qui enregistre la demande | `handoff` |
| 5 | **Magentic** | Un manager qui planifie et replanifie | Plan d'intégration complet d'une nouvelle recrue, de J-10 à J+30 | `magentic` |

Pour choisir le bon pattern selon votre besoin : [docs/choisir-un-pattern.md](docs/choisir-un-pattern.md).

## Démarrage rapide (mode démo, 0 €)

Il faut Python 3.11 ou plus récent.

**Windows** (invite de commandes ou PowerShell) :

```bat
git clone https://github.com/technicalandcloud/foundry-orchestration-lab.git
cd foundry-orchestration-lab
python -m venv .venv
.venv\Scripts\activate
python -m pip install -e .
```

**macOS / Linux** :

```bash
git clone https://github.com/technicalandcloud/foundry-orchestration-lab.git
cd foundry-orchestration-lab
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

> Utilisez `python -m pip` et non `pip` tout court : c'est la garantie que le lab
> s'installe dans l'environnement que vous venez d'activer. Sinon, vous risquez
> l'erreur `No module named orchestration_lab`.

Ensuite, sur tous les systèmes :

```bash
python -m orchestration_lab --list --lang fr
python -m orchestration_lab sequential --lang fr
python -m orchestration_lab all --lang fr
python -m orchestration_lab --web      # la même chose dans une page web pédagogique
```

![Le pattern group chat en mode démo](docs/images/group-chat-fr.svg)

En mode `demo`, les réponses des agents sont **écrites d'avance**, mais tout le reste est
réel : l'orchestration, les appels d'outils, les transferts entre agents, le registre de
progression de Magentic. C'est idéal pour comprendre la mécanique, répéter une démo ou
faire tourner la CI. Pour voir de vrais modèles raisonner, passez à Ollama ou à Microsoft Foundry (voir plus bas).

## Tout vérifier de bout en bout

Une commande lance les 5 patterns sur chaque fournisseur configuré, dans les deux
langues, et vérifie l'**orchestration** (pas la formulation) :

```bash
python -m orchestration_lab --check --provider all
```

| Pattern | Ce qui est vérifié |
|---|---|
| Séquentiel | Les trois agents ont parlé dans l'ordre prévu ; l'analyste a utilisé ses outils |
| Concurrent | Les trois experts ont répondu, et une synthèse est sortie |
| Group chat | Le relecteur a approuvé avant la limite de 8 tours |
| Handoff | L'accueil a transféré vers `leave`, qui a enregistré la demande |
| Magentic | Le manager a délégué aux trois agents et a terminé |
| Tous | Aucune erreur, un résultat final, une réponse dans la langue demandée |

✅ signifie que l'orchestration s'est déroulée comme prévu, ⚠️ qu'elle a marché mais qu'un
vrai modèle a pris un autre chemin (un outil sauté, par exemple), ❌ que quelque chose est
cassé. Les fournisseurs non configurés (Ollama arrêté, pas encore de `azd up` pour Foundry) sont
ignorés avec la raison, et une erreur de connexion ou d'authentification est accompagnée
d'une piste pour la corriger.

Pour cibler : `--provider ollama`, `--lang fr`, ou un seul pattern
(`python -m orchestration_lab handoff --check --provider foundry`).

## Français ou anglais

Le lab choisit la langue dans cet ordre : l'option `--lang fr|en`, la variable
`LAB_LANG` (dans le `.env` ou votre terminal), puis la langue de votre système. Pour ne
plus taper `--lang fr`, ajoutez `LAB_LANG=fr` dans votre `.env`. La page web a un bouton
**FR / EN** et suit par défaut la langue de votre navigateur.

Le code lui-même (noms de fonctions, d'agents et d'outils) est en anglais, la norme sur
GitHub. Ce qui change avec la langue, c'est tout ce qui est affiché ou envoyé au modèle :
les instructions des agents, les données RH, les réponses du mode démo, la console et la
page web.

Les anciennes options françaises restent acceptées : `sequentiel`, `tous`, `--liste`,
`--tache`, `--interactif`.

## L'interface web pédagogique

Pour montrer le lab à un public, ou simplement mieux comprendre la différence entre
les patterns, lancez la page web locale :

```bash
python -m orchestration_lab --web
```

Elle s'ouvre sur http://127.0.0.1:8000 (et n'est joignable que depuis votre machine).

![L'interface web, pattern group chat](docs/images/web-fr.png)

- **Le schéma du pattern s'allume en direct** : vous voyez quel agent travaille.
- **Des encadrés 💡 expliquent chaque décision d'orchestration** au moment où elle se produit :
  pourquoi l'orchestrateur relance un tour, pourquoi l'agent d'accueil transfère, ce que contient
  le registre du manager Magentic. Ils se désactivent d'un clic pour une démo plus sobre.
- **Le panneau « Comprendre ce pattern »** résume qui décide, l'analogie, quand l'utiliser, le piège,
  le garde-fou du lab, et affiche **le vrai code** du pattern.
- **Le pattern concurrent s'affiche en colonnes**, une par expert : le parallélisme se voit.
- **Le handoff devient un dialogue** : répondez à l'agent directement dans la page.
- **L'onglet « Comparer les 5 patterns »** place les patterns côte à côte et compare vos exécutions :
  nombre d'interventions, d'outils appelés, de décisions d'orchestration.
- **La vitesse du mode démo** se règle (rapide, normale, lente) pour s'adapter à vos explications à l'oral.

Toutes les options marchent aussi : `--provider foundry`, `--trace`, `--port 8080`.

## Passer à un vrai modèle

Le mode `demo` est gratuit et hors ligne, mais ses réponses sont écrites d'avance. Pour
voir de vrais modèles raisonner, deux options :

| | Ollama | Microsoft Foundry |
|---|---|---|
| Où tourne le modèle | Sur votre machine | Dans Azure |
| Coût | Gratuit | Paiement au token, quelques centimes pour les 5 patterns |
| Ce qu'il faut | Une machine avec 8 Go de RAM ou plus | Un abonnement Azure |
| Qualité | Bonne sur les patterns simples, moins fiable sur Magentic | Les meilleurs résultats, plus le traçage dans le portail |
| Temps d'installation | ~10 minutes (surtout le téléchargement du modèle) | ~10 minutes |

Les deux font tourner le même code : seul `--provider` change.

### Option A : Ollama (gratuit, sur votre machine)

#### Étape 1 : installer Ollama

| Système | Commande |
|---|---|
| Windows | `winget install Ollama.Ollama`, ou l'installeur de [ollama.com/download](https://ollama.com/download) |
| macOS | `brew install ollama`, ou l'application de [ollama.com/download](https://ollama.com/download) |
| Linux | `curl -fsSL https://ollama.com/install.sh \| sh` |

Sous Windows et macOS, Ollama démarre en arrière-plan (icône dans la barre des tâches ou
la barre de menus). Sous Linux, lancez `ollama serve` s'il ne tourne pas comme service.

#### Étape 2 : télécharger un modèle qui gère les outils

Les agents appellent des outils (fiches, politiques, demandes de congés) : le modèle doit
gérer l'**appel d'outils**. `qwen2.5:7b` est un bon choix par défaut (environ 4,7 Go) :

```bash
ollama pull qwen2.5:7b
ollama list          # le modèle doit apparaître ici
```

Autres modèles qui gèrent les outils : `llama3.1:8b`, `mistral-nemo`. Pour en changer,
mettez `OLLAMA_MODEL=llama3.1:8b` dans votre `.env`.

#### Étape 3 : vérifier que ça marche

```bash
python -m orchestration_lab --check --provider ollama
```

Comptez quelques minutes : le modèle tourne sur votre processeur ou votre carte
graphique. ✅ signifie que l'orchestration a fonctionné. Un ⚠️ est fréquent avec les
petits modèles locaux (un outil sauté, par exemple) : la note précise lequel.

#### Étape 4 : l'utiliser

```bash
python -m orchestration_lab sequential --provider ollama --lang fr
python -m orchestration_lab handoff --provider ollama --interactive
python -m orchestration_lab --web          # puis cliquez sur le bouton « ollama »
```

Pour faire d'Ollama le fournisseur par défaut, mettez `MODEL_PROVIDER=ollama` dans votre `.env`.

| Symptôme | Solution |
|---|---|
| `Ollama ne répond pas sur http://localhost:11434` | Lancez l'application Ollama (Windows, macOS) ou `ollama serve` (Linux). |
| `modèle qwen2.5:7b absent` | `ollama pull qwen2.5:7b` |
| Erreur « does not support tools » | Choisissez un modèle qui gère l'appel d'outils (voir l'étape 2). |
| Très lent, ou Magentic ne termine pas | Une limite normale des petits modèles locaux : essayez `--provider foundry` pour Magentic. |

### Option B : Microsoft Foundry (dans Azure)

#### Ce qu'il faut

- **Un abonnement Azure** sur lequel vous pouvez créer des ressources **et attribuer des
  rôles** (Propriétaire, ou Contributeur + Administrateur du contrôle d'accès en fonction
  du rôle). Le modèle de déploiement vous donne le rôle *Azure AI User* sur la ressource Foundry.
- **Azure CLI** et **Azure Developer CLI (azd)** :

  | Système | Commande |
  |---|---|
  | Windows | `winget install Microsoft.AzureCLI` puis `winget install Microsoft.Azd` |
  | macOS | `brew install azure-cli` puis `brew tap azure/azd && brew install azd` |
  | Linux | [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli-linux) et [azd](https://learn.microsoft.com/azure/developer/azure-developer-cli/install-azd) |

  Fermez et rouvrez votre terminal, puis vérifiez : `az version` et `azd version`.

#### Étape 1 : se connecter

```bash
az login          # ouvre le navigateur ; choisissez le compte et l'abonnement
azd auth login
```

#### Étape 2 : déployer Foundry (~5 minutes)

Depuis le dossier du dépôt :

```bash
azd up
```

`azd` pose quelques questions :
1. **Nom de l'environnement** : un nom court, par exemple `orchestration-lab`. Il donne son nom au groupe de ressources `rg-orchestration-lab`.
2. **Tenant** (si votre compte en a plusieurs) et **abonnement** : choisissez les vôtres.
3. **Région** : choisissez **Sweden Central** (`swedencentral`), où le modèle est disponible.

Il crée ensuite :
- une ressource **Foundry** et un **projet** ;
- un déploiement **gpt-5.4-mini** en GlobalStandard (paiement au token, aucun coût fixe) ;
- **Application Insights**, relié au projet pour le traçage ;
- le rôle **Azure AI User** pour vous. L'authentification passe par Entra ID : les clés d'API sont désactivées.

À la fin, le hook `postprovision` écrit trois lignes dans votre `.env` :
`MODEL_PROVIDER=foundry`, `FOUNDRY_PROJECT_ENDPOINT=…` et `FOUNDRY_MODEL=…`.
À partir de là, **Foundry devient le fournisseur par défaut** ; ajoutez `--provider demo` pour revenir au mode démo.

#### Étape 3 : vérifier que ça marche

```bash
python -m orchestration_lab --check --provider foundry
```

Vous devez obtenir un tableau de ✅, un par pattern et par langue. Un ⚠️ signifie que le
modèle a pris un autre chemin (un outil sauté, par exemple) ; la note précise lequel.

#### Étape 4 : l'utiliser

```bash
python -m orchestration_lab all --trace --lang fr       # les 5 patterns, avec traçage
python -m orchestration_lab handoff --interactive       # un vrai dialogue avec le service congés
python -m orchestration_lab --web                       # la page web, bouton « foundry »
```

Avec `--interactive`, le pattern handoff devient un vrai dialogue : après chaque réponse,
vous pouvez relancer l'agent (« et combien de RTT me reste-t-il ? »).

Avec `--trace`, chaque exécution apparaît dans le [portail Foundry](https://ai.azure.com),
onglet **Traçage** de votre projet : l'arbre des appels d'agents, les outils appelés, les
tokens consommés. C'est le meilleur moyen de comparer le coût des patterns.

#### Étape 5 : faire le ménage

```bash
azd down --purge
```

Cette commande supprime tout ce que `azd up` a créé. Lancez-la quand vous avez fini, pour ne rien laisser tourner.

| Symptôme | Solution |
|---|---|
| `The 'location' property must be specified` | Aucune région n'a été enregistrée : `azd env set AZURE_LOCATION swedencentral`, puis relancez `azd up`. |
| `RequestConflict: Another operation is in progress` | Deux opérations ont visé la ressource Foundry en même temps. Relancez `azd up` : ce qui existe déjà est conservé. |
| `Variable FOUNDRY_PROJECT_ENDPOINT manquante` | `azd up` n'est pas allé au bout, ou le `.env` n'a pas été écrit. `azd env get-values` affiche les valeurs : copiez-les dans le `.env`. |
| Erreur 401 ou 403 juste après `azd up` | Le rôle met quelques minutes à se propager. Attendez 5 minutes, vérifiez que `az login` utilise le même compte, puis réessayez. |
| `azd up` échoue sur l'attribution du rôle | Votre compte ne peut pas attribuer de rôles sur l'abonnement : demandez le rôle *Administrateur du contrôle d'accès en fonction du rôle*, ou faites lancer `azd up` par un administrateur. |
| Modèle ou quota indisponible dans la région | `azd env set AZURE_LOCATION francecentral` (ou une autre région), puis relancez `azd up`. Vérifiez la [disponibilité du modèle par région](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure-region-availability). |
| Erreur `AzureCliCredential` | Votre session Azure a expiré : `az login`. |

## Structure du dépôt

```
src/orchestration_lab/
├── patterns/
│   ├── p1_sequential.py     ← chaque fichier tient en une page : à lire en premier
│   ├── p2_concurrent.py
│   ├── p3_group_chat.py
│   ├── p4_handoff.py
│   └── p5_magentic.py
├── agents.py                ← les agents RH (instructions, outils)
├── tools.py                 ← les outils métier (fiches, soldes, politiques, demandes)
├── scenario/                ← les données fictives de Néolia (politiques en fr et en en)
├── i18n.py                  ← le choix de la langue (fr / en)
├── config.py                ← le choix du fournisseur (demo, ollama, foundry)
├── demo_client.py           ← le client scripté du mode démo
├── display.py               ← l'affichage console (couleurs par agent)
├── runner.py                ← l'exécution : flux d'événements, dialogue, traces
├── check.py                 ← la vérification de bout en bout (--check)
├── web.py                   ← le serveur de l'interface web (FastAPI + WebSocket)
└── web/index.html           ← la page web pédagogique
infra/                       ← Bicep pour azd (Foundry, modèle, traces, rôle)
tests/                       ← tests de bout en bout en mode démo, dans les deux langues
docs/choisir-un-pattern.md   ← quel pattern pour quel besoin
```

## Exercices pour aller plus loin

1. **Séquentiel** : ajoutez un agent traducteur en fin de chaîne. Une ligne à modifier.
2. **Concurrent** : remplacez l'agent de synthèse par un vote à la majorité, sans LLM.
3. **Group chat** : remplacez `selection_func` par `orchestrator_agent=...`, pour qu'un LLM choisisse qui parle. Comparez le nombre de tours et les tokens consommés.
4. **Handoff** : ajoutez un spécialiste « mutuelle » avec son propre outil, et vérifiez que l'accueil le trouve seul.
5. **Magentic** : activez `enable_plan_review=True` pour valider le plan du manager avant son exécution (humain dans la boucle).

## Pièges que ce lab évite

- **Un critère d'arrêt sur un mot-clé noyé dans le texte.** Une réponse « *not ready* » contient « ready ». Ici, le relecteur doit **commencer** sa réponse par « APPROUVÉ » (voir `is_approved()` et son test).
- **Un handoff simulé par un `if "status" in texte`.** Ici, les outils `handoff_to_<agent>` sont générés par le framework, et c'est le modèle qui décide de les appeler.
- **Une démo Magentic qui bascule en silence sur une simulation.** Ici, si quelque chose échoue, l'erreur s'affiche.
- **Des dépendances non épinglées.** Agent Framework évolue vite : les versions sont fixées dans `pyproject.toml`, et la CI hebdomadaire signale les casses.

## Ressources

- [Microsoft Agent Framework](https://github.com/microsoft/agent-framework)
- [Patterns d'orchestration d'agents IA (Azure Architecture Center)](https://learn.microsoft.com/azure/architecture/ai-ml/guide/ai-agent-design-patterns)
- [Magentic-One (Microsoft Research)](https://www.microsoft.com/research/articles/magentic-one-a-generalist-multi-agent-system-for-solving-complex-tasks/)
- [Rôles RBAC de Microsoft Foundry](https://learn.microsoft.com/azure/foundry/concepts/rbac-foundry)

## Licence

MIT
