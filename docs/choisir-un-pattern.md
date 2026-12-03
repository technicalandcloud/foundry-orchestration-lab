# Quel pattern pour quel besoin ?

[🇬🇧 English](choosing-a-pattern.md) · 🇫🇷 Français

La vraie question est toujours la même : **qui décide quel agent parle, et quand ?**

```
Prévisible, peu coûteux                                    Autonome, plus coûteux
◄──────────────────────────────────────────────────────────────────────────────►
 Séquentiel      Concurrent       Group chat        Handoff          Magentic
 (ordre fixe)    (en parallèle)   (un animateur)    (l'agent passe   (un manager
                                                     la main)         planifie)
```

## Arbre de décision

1. **Les étapes sont connues et toujours dans le même ordre ?** → **Séquentiel**
2. **Plusieurs avis indépendants sur la même question ?** → **Concurrent**
3. **Un texte à faire valider ou critiquer en plusieurs allers-retours ?** → **Group chat**
4. **On ne sait pas à l'avance quel spécialiste sera nécessaire ?** → **Handoff**
5. **La tâche est ouverte et on ne connaît même pas les étapes ?** → **Magentic**

En cas de doute, commencez par le plus simple qui marche. Un séquentiel bien conçu bat
souvent un Magentic mal cadré.

## Comparatif

| | Séquentiel | Concurrent | Group chat | Handoff | Magentic |
|---|---|---|---|---|---|
| Ordre | Fixe | Aucun (parallèle) | Dynamique | Dynamique | Dynamique et replanifié |
| Agents actifs | Un à la fois | Tous en même temps | Un à la fois | Un à la fois | Un à la fois |
| Contexte partagé | Toute la chaîne | Non (isolés) | Oui, tout le monde voit tout | Oui, la conversation suit | Oui, plus les registres du manager |
| Qui décide | Le développeur | Personne, on agrège | L'orchestrateur | L'agent actif | Le manager |
| Coût en tokens | Faible | Moyen | Élevé (croît à chaque tour) | Faible à moyen | Le plus élevé |
| Prévisibilité | ★★★★★ | ★★★★☆ | ★★★☆☆ | ★★☆☆☆ | ★☆☆☆☆ |
| Risque principal | Une erreur se propage | Avis contradictoires à fusionner | Tourne en rond sans critère d'arrêt | Mauvais routage, boucles de transfert | Dérive, coût, débogage difficile |
| Garde-fou dans ce lab | Relecteur en fin de chaîne | Agent de synthèse | « APPROUVÉ » + 8 tours maximum | Retour à l'accueil possible | 10 tours max, replanification après 2 tours sans progrès |

## La nuance qui piège tout le monde : group chat ou handoff ?

- **Group chat** : un animateur central distribue la parole, et tout le monde entend tout.
- **Handoff** : pas d'animateur, chaque agent passe le relais au suivant, comme un standard téléphonique.

## Et Magentic, par rapport au group chat ?

Les deux ont un chef. Celui du group chat se contente de distribuer la parole. Celui de
Magentic tient deux registres :
- le **registre de tâche** : faits connus, faits à vérifier, plan ;
- le **registre de progression**, mis à jour à chaque tour : est-ce fini ? tourne-t-on en
  rond ? qui parle ensuite, avec quelle consigne ?

S'il constate qu'on stagne, il **refait son plan**. C'est ce qui le rend puissant, et
difficile à prévoir.
