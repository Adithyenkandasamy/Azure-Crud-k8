# Azure CRUD + Kubernetes Learning Notes

## 1. What is a Resource Group?
Yes — a **Resource Group** (`rg-crud-k8s`) is just a logical folder in Azure that groups all the resources for one application (your Container Registry, Kubernetes cluster, VMs, load balancer, etc.).

Why group them together?
- **Permissions**: You can grant your CI/CD token access to just that one Resource Group instead of your whole Azure account.
- **Billing & Cleanup**: You can see the cost of one app together, and delete everything cleanly with a single command (`az group delete`).

---

## 2. Commands Used & What Each One Does

### Check Allowed Regions (Student Pack)
Azure for Students restricts which regions you can deploy to. This lists the permitted regions:
```powershell
az policy assignment list --query "[].parameters.listOfAllowedLocations.value" -o json
```

### Create the Resource Group
Creates the folder `rg-crud-k8s` in an allowed region (`centralindia`):
```powershell
az group create --name rg-crud-k8s --location centralindia
```

### Register Azure Resource Providers
Before creating certain Azure services for the first time on a new subscription, you must enable their namespaces:
```powershell
az provider register --namespace Microsoft.ContainerRegistry --wait
az provider register --namespace Microsoft.ContainerService --wait
```

### Create Azure Container Registry (ACR)
Creates a private Docker image registry (`crudlearning01.azurecr.io`) on the low-cost `Basic` plan:
```powershell
az acr create --resource-group rg-crud-k8s --name crudlearning01 --sku Basic --location centralindia
```

### Create Azure Kubernetes Service (AKS) Cluster
Provisions the managed Kubernetes control plane + 1 Linux VM (`Standard_B2s`) and connects it to your ACR (`--attach-acr`) so it can pull your Docker images:
```powershell
az aks create --resource-group rg-crud-k8s --name my-crud-aks --node-count 1 --node-vm-size Standard_B2s --location centralindia --attach-acr crudlearning01 --generate-ssh-keys
```

### Create CI/CD Credentials (Service Principal)
Creates an app identity (`github-crud-k8s`) with `Contributor` permission scoped only to `rg-crud-k8s`, and outputs JSON for the `AZURE_CREDENTIALS` GitHub Secret:
```powershell
$SUB_ID = az account show --query id -o tsv
az ad sp create-for-rbac --name "github-crud-k8s" --role contributor --scopes "/subscriptions/$SUB_ID/resourceGroups/rg-crud-k8s" --sdk-auth
```

---

## 3. Useful Everyday Commands

### Connect `kubectl` to your AKS cluster
```powershell
az aks get-credentials --resource-group rg-crud-k8s --name my-crud-aks
kubectl get nodes
kubectl get pods
kubectl get service crud-api-service
```

### Pause / Resume AKS (Save Student Credits)
```powershell
az aks stop --resource-group rg-crud-k8s --name my-crud-aks
az aks start --resource-group rg-crud-k8s --name my-crud-aks
```

### Delete Everything in the Resource Group
```powershell
az group delete --name rg-crud-k8s --yes --no-wait
```


az aks get-credentials --resource-group rg-crud-k8s --name my-crud-aks
kubectl get pods
kubectl get service crud-api-service

When you're done testing, pause the cluster with az aks stop --resource-group rg-crud-k8s --name my-crud-aks to save your Student Pack credits.