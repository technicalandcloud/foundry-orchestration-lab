// Minimal infrastructure for the lab: a Microsoft Foundry project, a model, and tracing.
//
//   Resource group
//   ├── Foundry (Microsoft.CognitiveServices/accounts, kind AIServices)
//   │   ├── project
//   │   │   └── Application Insights connection  → "Tracing" tab in the portal
//   │   └── model deployment (GlobalStandard, pay per token)
//   ├── Log Analytics + Application Insights
//   └── "Azure AI User" role for you (Entra ID authentication, no key)

targetScope = 'subscription'

@minLength(1)
@maxLength(40)
@description('azd environment name, used to name the resources.')
param environmentName string

@minLength(1)
@description('Azure region, asked by azd on the first "azd up". Pick one where the model is available in GlobalStandard (e.g. swedencentral).')
@metadata({ azd: { type: 'location' } })
param location string

@description('Model to deploy.')
param modelName string = 'gpt-5.4-mini'

@description('Model version.')
param modelVersion string = '2026-03-17'

@description('Capacity in thousands of tokens per minute. 30 is plenty for the lab.')
param modelCapacity int = 30

@description('Object ID of the user running the lab (filled in automatically by azd).')
param principalId string = ''

@description('Type of that identity: "User" for a person, "ServicePrincipal" when azd runs in CI with a service principal.')
@allowed(['User', 'ServicePrincipal'])
param principalType string = 'User'

var suffix = toLower(uniqueString(subscription().id, environmentName, location))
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
    foundryName: 'foundry-${suffix}'
    projectName: 'lab-orchestration'
    modelName: modelName
    modelVersion: modelVersion
    modelCapacity: modelCapacity
    principalId: principalId
    principalType: principalType
    suffix: suffix
  }
}

output AZURE_RESOURCE_GROUP string = rg.name
output FOUNDRY_PROJECT_ENDPOINT string = foundry.outputs.projectEndpoint
output FOUNDRY_MODEL string = foundry.outputs.deploymentName
