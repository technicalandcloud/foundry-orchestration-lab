# Lab : les 5 patterns d'orchestration multi-agents avec Microsoft Foundry

Un même scénario, **un assistant RH**, construit cinq fois avec les cinq patterns
d'orchestration de [Microsoft Agent Framework](https://github.com/microsoft/agent-framework) :
séquentiel, concurrent, group chat, handoff et Magentic.

- ✅ **Builders officiels** d'Agent Framework 1.x (`SequentialBuilder`, `ConcurrentBuilder`, `GroupChatBuilder`, `HandoffBuilder`, `MagenticBuilder`), versions épinglées.
- ✅ **Démarrage en 30 secondes, sans clé ni coût** grâce au mode `demo`.
- ✅ **4 fournisseurs** : démo hors ligne, GitHub Models (gratuit), Ollama (local), Microsoft Foundry.
- ✅ **Vrais outils** : les agents lisent des données RH locales (fiches, soldes, politiques), rien n'est inventé.
- ✅ **Foundry déployé en une commande** (`azd up`), authentification Entra ID, traces dans le portail.
- ✅ **Testé en CI** chaque semaine, pour détecter tôt une casse liée à une nouvelle version du framework.

> L'entreprise « Néolia » et toutes ses données sont fictives.

## Les 5 patterns en un coup d'œil

| # | Pattern | Qui décide qui parle ? | Le scénario RH | Commande |
|---|---|---|---|---|
| 1 | **Séquentiel** | Le développeur, à l'avance | Analyste → rédacteur → relecteur : l'e-mail de bienvenue d'une nouvelle recrue | `sequentiel` |
| 2 | **Concurrent** | Personne : tous en parallèle, puis synthèse | Juriste, manager et référent QVT évaluent une demande de télétravail | `concurrent` |
| 3 | **Group chat** | Un orchestrateur central | Rédacteur ⇄ relecteur sur une offre d'emploi, jusqu'à « APPROUVÉ » | `group-chat` |
| 4 | **Handoff** | L'agent actif lui-même | L'accueil RH transfère au service congés, qui enregistre la demande | `handoff` |
| 5 | **Magentic** | Un manager qui planifie et replanifie | Plan d'intégration complet d'une nouvelle recrue, de J-10 à J+30 | `magentic` |

Pour choisir le bon pattern selon votre besoin : [docs/choisir-un-pattern.md](docs/choisir-un-pattern.md).

## Démarrage rapide (mode démo, 0 €)

Il faut Python 3.11 ou plus récent.

```bash
git clone https://github.com/technicalandcloud/foundry-orchestration-lab.git
cd foundry-orchestration-lab
python -m venv .venv && source .venv/bin/activate   # Windows : .venv\Scripts\activate
pip install -e .

python -m orchestration_lab --liste
python -m orchestration_lab sequentiel
python -m orchestration_lab tous
```

![Le pattern group chat en mode démo](docs/images/group-chat.svg)

En mode `demo`, les réponses des agents sont **écrites d'avance**, mais tout le reste est
réel : l'orchestration, les appels d'outils, les transferts entre agents, le registre de
progression de Magentic. C'est idéal pour comprendre la mécanique, répéter une démo ou
faire tourner la CI. Pour voir de vrais modèles raisonner, passez à un des modes ci-dessous.

## Passer à un vrai modèle

Copiez `.env.example` en `.env`, puis choisissez un fournisseur. Vous pouvez aussi le
choisir à chaque lancement avec `--provider`.

| Fournisseur | Coût | Ce qu'il faut |
|---|---|---|
| `demo` | 0 €, hors ligne | Rien |
| `github` | 0 € (quota gratuit, limité) | Un [token GitHub](https://github.com/settings/personal-access-tokens/new) avec la permission **Models: read**, dans `GITHUB_TOKEN` |
| `ollama` | 0 €, sur votre machine | [Ollama](https://ollama.com) et un modèle qui gère les outils : `ollama pull qwen2.5:7b` |
| `foundry` | Quelques centimes par exécution | Un abonnement Azure, voir ci-dessous |

```bash
python -m orchestration_lab handoff --provider github --interactif
python -m orchestration_lab magentic --provider ollama
```

Avec `--interactif`, le pattern handoff devient un vrai dialogue : après chaque réponse,
vous pouvez relancer l'agent (« et combien de RTT me reste-t-il ? »).

### Microsoft Foundry en une commande

Il faut [Azure Developer CLI](https://learn.microsoft.com/azure/developer/azure-developer-cli/install-azd) et Azure CLI.

```bash
az login
azd auth login
azd up          # ~5 min : Foundry + projet + modèle + Application Insights + rôle
python -m orchestration_lab tous --provider foundry --trace
```

`azd up` crée un groupe de ressources `rg-<environnement>` qui contient :
- une ressource **Foundry** et un **projet** ;
- un déploiement **gpt-5.4-mini** en GlobalStandard (paiement au token, aucun coût fixe) ;
- **Application Insights**, relié au projet ;
- le rôle **Azure AI User** pour vous. L'authentification passe par Entra ID : les clés d'API sont désactivées.

Le hook `postprovision` écrit ensuite l'endpoint du projet dans votre `.env`.

Avec `--trace`, chaque exécution apparaît dans le portail Foundry (onglet **Traçage**) :
l'arbre des appels d'agents, les outils appelés, les tokens consommés. C'est le meilleur
moyen de comparer le coût des patterns.

Pour changer de région ou de modèle : `azd env set AZURE_LOCATION francecentral` avant
`azd up`, ou modifiez les paramètres de `infra/main.bicep`. Vérifiez d'abord que le modèle
est [disponible dans la région](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure-region-availability).

Pour tout supprimer : `azd down --purge`.

## Structure du dépôt

```
src/orchestration_lab/
├── patterns/
│   ├── p1_sequentiel.py     ← chaque fichier tient en une page : à lire en premier
│   ├── p2_concurrent.py
│   ├── p3_group_chat.py
│   ├── p4_handoff.py
│   └── p5_magentic.py
├── agents.py                ← les agents RH (instructions, outils)
├── tools.py                 ← les outils métier (fiches, soldes, politiques, demandes)
├── scenario/                ← les données fictives de Néolia
├── config.py                ← le choix du fournisseur (demo, github, ollama, foundry)
├── demo_client.py           ← le client scripté du mode démo
├── affichage.py             ← l'affichage console (couleurs par agent)
└── execution.py             ← l'exécution : flux d'événements, dialogue, traces
infra/                       ← Bicep pour azd (Foundry, modèle, traces, rôle)
tests/                       ← tests de bout en bout en mode démo
docs/choisir-un-pattern.md   ← quel pattern pour quel besoin
```

## Exercices pour aller plus loin

1. **Séquentiel** : ajoutez un agent traducteur en fin de chaîne. Une ligne à modifier.
2. **Concurrent** : remplacez l'agent de synthèse par un vote à la majorité, sans LLM.
3. **Group chat** : remplacez `selection_func` par `orchestrator_agent=...`, pour qu'un LLM choisisse qui parle. Comparez le nombre de tours et les tokens consommés.
4. **Handoff** : ajoutez un spécialiste « mutuelle » avec son propre outil, et vérifiez que l'accueil le trouve seul.
5. **Magentic** : activez `enable_plan_review=True` pour valider le plan du manager avant son exécution (humain dans la boucle).

## Pièges que ce lab évite

- **Un critère d'arrêt sur un mot-clé noyé dans le texte.** Une réponse « *not ready* » contient « ready ». Ici, le relecteur doit **commencer** sa réponse par « APPROUVÉ » (voir `approuve()` et son test).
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
