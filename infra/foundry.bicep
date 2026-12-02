param location string
param tags object
param nomFoundry string
param nomProjet string
param modelName string
param modelVersion string
param modelCapacity int
param principalId string
param suffixe string

// Rôle intégré « Azure AI User » (renommé « Foundry User » dans le portail).
var roleAzureAiUser = '53ca6127-db72-4b80-b1b0-d745d6d5456d'

resource logs 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: 'log-${suffixe}'
  location: location
  tags: tags
  properties: {
    sku: { name: 'PerGB2018' }
    retentionInDays: 30
  }
}

resource appInsights 'Microsoft.Insights/components@2020-02-02' = {
  name: 'appi-${suffixe}'
  location: location
  tags: tags
  kind: 'web'
  properties: {
    Application_Type: 'web'
    WorkspaceResourceId: logs.id
  }
}

resource foundry 'Microsoft.CognitiveServices/accounts@2025-06-01' = {
  name: nomFoundry
  location: location
  tags: tags
  kind: 'AIServices'
  sku: { name: 'S0' }
  identity: { type: 'SystemAssigned' }
  properties: {
    allowProjectManagement: true
    customSubDomainName: nomFoundry
    publicNetworkAccess: 'Enabled'
    disableLocalAuth: true // Entra ID uniquement : aucune clé d'API à faire fuiter
  }
}

resource projet 'Microsoft.CognitiveServices/accounts/projects@2025-06-01' = {
  parent: foundry
  name: nomProjet
  location: location
  tags: tags
  identity: { type: 'SystemAssigned' }
  properties: {
    displayName: 'Lab orchestration multi-agents'
    description: 'Les 5 patterns d\'orchestration de Microsoft Agent Framework'
  }
}

resource deploiement 'Microsoft.CognitiveServices/accounts/deployments@2025-06-01' = {
  parent: foundry
  name: modelName
  sku: {
    name: 'GlobalStandard'
    capacity: modelCapacity
  }
  properties: {
    model: {
      format: 'OpenAI'
      name: modelName
      version: modelVersion
    }
  }
}

// Relie Application Insights au projet : les traces apparaissent dans le portail Foundry.
resource connexionTraces 'Microsoft.CognitiveServices/accounts/projects/connections@2025-06-01' = {
  parent: projet
  name: 'appinsights'
  properties: {
    category: 'AppInsights'
    target: appInsights.id
    authType: 'ApiKey'
    isSharedToAll: true
    credentials: {
      key: appInsights.properties.ConnectionString
    }
    metadata: {
      ApiType: 'Azure'
      ResourceId: appInsights.id
    }
  }
}

resource roleUtilisateur 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (!empty(principalId)) {
  name: guid(foundry.id, principalId, roleAzureAiUser)
  scope: foundry
  properties: {
    principalId: principalId
    principalType: 'User'
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roleAzureAiUser)
  }
}

output projectEndpoint string = 'https://${nomFoundry}.services.ai.azure.com/api/projects/${projet.name}'
output deploymentName string = deploiement.name
