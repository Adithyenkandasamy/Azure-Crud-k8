# Azure CRUD + Kubernetes Learning Notes (Working Playbook)

## 1. What is a Resource Group?
A **Resource Group** (`rg-crud-k8s`) is a logical folder in Azure that groups all the resources for one application (Container Registry, Kubernetes cluster, VMs, load balancer, etc.).

Why group them together?
- **Permissions**: You can grant your CI/CD token access to just that one Resource Group instead of your whole Azure account.
- **Billing & Cleanup**: You can see the cost of one app together, and delete everything cleanly with a single command (`az group delete`).

---

## 2. Commands That Worked (Step-by-Step)

### Step 1: Check Allowed Regions (Azure for Students)
Azure for Students restricts which regions you can deploy to. Check your allowed list first:
```powershell
az policy assignment list --query "[].parameters.listOfAllowedLocations.value" -o json
```
*(In our case, allowed regions were `centralindia`, `southeastasia`, `malaysiawest`, `austriaeast`, `uaenorth` — `eastus` was blocked.)*

### Step 2: Create the Resource Group
```powershell
az group create --name rg-crud-k8s --location centralindia
```

### Step 3: Register Azure Resource Providers
Must be registered once per subscription before creating ACR/AKS:
```powershell
az provider register --namespace Microsoft.ContainerRegistry --wait
az provider register --namespace Microsoft.ContainerService --wait
```

### Step 4: Create Azure Container Registry (ACR)
Creates a private Docker registry (`crudlearning01.azurecr.io`) on the low-cost `Basic` tier:
```powershell
az acr create --resource-group rg-crud-k8s --name crudlearning01 --sku Basic --location centralindia
```

### Step 5: Create Azure Kubernetes Service (AKS) Cluster
Creates the Kubernetes cluster + 1 Linux VM (`Standard_B2als_v2` — lowest-cost x86_64 VM allowed in `centralindia` on Student Pack, since `Standard_B2s` v1 is blocked) and attaches ACR:
```powershell
az aks create --resource-group rg-crud-k8s --name my-crud-aks --node-count 1 --node-vm-size Standard_B2als_v2 --location centralindia --attach-acr crudlearning01 --generate-ssh-keys
```

### Step 6: Create CI/CD Credentials (Service Principal)
Creates an app identity (`github-crud-k8s`) with `Contributor` access scoped only to `rg-crud-k8s`:
```powershell
$SUB_ID = az account show --query id -o tsv
az ad sp create-for-rbac --name "github-crud-k8s" --role contributor --scopes "/subscriptions/$SUB_ID/resourceGroups/rg-crud-k8s" --sdk-auth
```

### Step 7: Add GitHub Repository Secrets
In GitHub → **Settings → Secrets and variables → Actions → Secrets**, add these 7 Repository secrets (used by `.github/workflows/ci-cd.yml`):
- `AZURE_CLIENT_ID` *(from `clientId`)*
- `AZURE_CLIENT_SECRET` *(from `clientSecret`)*
- `AZURE_SUBSCRIPTION_ID` *(from `subscriptionId`)*
- `AZURE_TENANT_ID` *(from `tenantId`)*
- `ACR_NAME` = `crudlearning01`
- `AZURE_RESOURCE_GROUP` = `rg-crud-k8s`
- `AKS_CLUSTER_NAME` = `my-crud-aks`

*(Also make sure `<ACR_NAME>` in `k8s/deployment.yaml` is replaced with `crudlearning01`, and `.env` is in `.gitignore`.)*

---

## 3. Connect, Verify & Test

### Check Created Azure Resources
```powershell
az resource list --output table
```

### Connect `kubectl` and Check Pods / Public IP
```powershell
az aks get-credentials --resource-group rg-crud-k8s --name my-crud-aks
kubectl get nodes
kubectl get pods
kubectl get service crud-api-service
```
Open `http://<EXTERNAL-IP>/docs` in your browser to test the API visually.

### Run Unit Tests Locally (with Coverage)
```bash
python -m pytest -v
```
*(In CI, `.github/workflows/ci-cd.yml` runs `python -m pytest -v --cov=app --cov-report=term-missing --cov-fail-under=96` so deployment only runs if coverage is above 95%.)*

---

## 4. Autoscaling & Load Testing

### Enable AKS Node Autoscaler (1 to 2 VMs)
Pod autoscaling is configured in `k8s/hpa.yaml` (`minReplicas: 2`, `maxReplicas: 6`, target CPU `70%`). To also autoscale VM nodes:
```powershell
az aks update --resource-group rg-crud-k8s --name my-crud-aks --enable-cluster-autoscaler --min-count 1 --max-count 2
```

### Watch HPA Live
```powershell
kubectl get hpa -w
```

### Generate Load Inside the Cluster (Fastest — no internet latency)
```powershell
kubectl run -it --rm load-generator --image=busybox --restart=Never -- /bin/sh -c "for i in $(seq 1 20); do (while true; do wget -q -O- http://crud-api-service/items > /dev/null; done) & done; wait"
```
Press `Ctrl+C` to stop (the temporary pod deletes automatically).

---

## 5. Save Student Credits (Stop / Start / Delete)

### Stop AKS When Not Testing (Won't Auto-Start)
```powershell
az aks stop --resource-group rg-crud-k8s --name my-crud-aks
```

### Check Power State (`Running` vs `Stopped`)
```powershell
az aks show --resource-group rg-crud-k8s --name my-crud-aks --query powerState.code -o tsv
```

### Start AKS Again
```powershell
az aks start --resource-group rg-crud-k8s --name my-crud-aks
```

### Delete Everything in the Resource Group
```powershell
az group delete --name rg-crud-k8s --yes --no-wait
```
