// Infrastructure minimale du lab : un projet Microsoft Foundry, un modèle, et le traçage.
//
//   Groupe de ressources
//   ├── Foundry (Microsoft.CognitiveServices/accounts, kind AIServices)
//   │   ├── projet
//   │   │   └── connexion Application Insights  → onglet « Traçage » du portail
//   │   └── déploiement du modèle (GlobalStandard, paiement au token)
//   ├── Log Analytics + Application Insights
//   └── rôle « Azure AI User » pour vous (authentification Entra ID, pas de clé)

targetScope = 'subscription'

@minLength(1)
@maxLength(40)
@description('Nom de l\'environnement azd, utilisé pour nommer les ressources.')
param environmentName string

@description('Région Azure. Le modèle doit y être disponible en GlobalStandard.')
param location string = 'swedencentral'

@description('Modèle à déployer.')
param modelName string = 'gpt-5.4-mini'

@description('Version du modèle.')
param modelVersion string = '2026-03-17'

@description('Capacité en milliers de tokens par minute. 30 suffit largement pour le lab.')
param modelCapacity int = 30

@description('Object ID de l\'utilisateur qui lance le lab (rempli automatiquement par azd).')
param principalId string = ''

var suffixe = toLower(uniqueString(subscription().id, environmentName, location))
var tags = { 'azd-env-name': environmentName, usage: 'lab-orchestration' }

resource rg 'Microsoft.Resources/resourceGroups@2024-03-01' = {
  name: 'rg-${environmentName}'
  location: location
  tags: tags
}

module foundry 'foundry.bicep' = {
  name: 'foundry'
  scope: rg
  params: {
    location: location
    tags: tags
    nomFoundry: 'foundry-${suffixe}'
    nomProjet: 'lab-orchestration'
    modelName: modelName
    modelVersion: modelVersion
    modelCapacity: modelCapacity
    principalId: principalId
    suffixe: suffixe
  }
}

output AZURE_RESOURCE_GROUP string = rg.name
output FOUNDRY_PROJECT_ENDPOINT string = foundry.outputs.projectEndpoint
output FOUNDRY_MODEL string = foundry.outputs.deploymentName
