# Partie 2 - Stockage et ingestion dans ClickHouse (Kubernetes)

Ce dossier regroupe les manifests Kubernetes pour déployer une instance **ClickHouse** persistante en local, créer automatiquement la table `job_metrics`, et y insérer des données de test via Python.

## Contenu du dossier

* `configmap.yaml` : script SQL d'initialisation pour créer la table `job_metrics` au premier démarrage.
* `clickhouse-deployment.yaml` : le `PersistentVolumeClaim` (`1Gi`) et le `Deployment` ClickHouse (1 replica).
* `clickhouse-service.yaml` : le `Service` (`ClusterIP`) exposant les ports `8123` (HTTP) et `9000` (natif).
* `send_metrics.py` : script Python qui génère 10 lignes aléatoires et les pousse en `TabSeparated` via l'API HTTP.

## Choix techniques

### 1. Deployment + PVC plutôt qu'un StatefulSet
Pour une seule instance sur un cluster de test local, un `Deployment` avec un `PersistentVolumeClaim` dédié est plus simple à lire et à maintenir. Le volume est monté sur `/var/lib/clickhouse` pour ne pas perdre les données en cas de redémarrage du pod.

J'ai aussi ajouté des `readinessProbe` et `livenessProbe` sur l'endpoint `/ping` de ClickHouse afin de s'assurer que le conteneur est vraiment prêt à recevoir des requêtes avant de le considérer `Ready`.

### 2. Initialisation automatique de la table (`configmap.yaml`)
Le script `init.sql` est monté dans `/docker-entrypoint-initdb.d/`. ClickHouse l'exécute automatiquement au premier lancement sur un volume vierge, ce qui évite d'avoir à créer la table à la main après le déploiement.

### 3. Service en `ClusterIP`
J'ai choisi `ClusterIP` plutôt que `NodePort` pour garder quelque chose de portable entre Minikube, k3d et Docker Desktop. En local, on y accède directement via `kubectl port-forward`.

### 4. Script d'ingestion (`send_metrics.py`)
* Utilise `requests` et le format `TabSeparated` (TSV) comme demandé.
* L'URL cible est surchargeable via la variable d'environnement `CLICKHOUSE_URL` (par défaut `http://localhost:8123`).
* Gestion basique des erreurs HTTP avec `raise_for_status()` et un `timeout=10` pour ne pas bloquer indéfiniment.

## Déploiement et tests

### Prérequis
* Un cluster Kubernetes local fonctionnel (Minikube, k3d, Docker Desktop...).
* `kubectl` configuré.
* Python 3 avec le module `requests` (`pip install requests` ou `uv pip install requests`).

### 1. Déployer ClickHouse
```bash
kubectl apply -f configmap.yaml
kubectl apply -f clickhouse-deployment.yaml
kubectl apply -f clickhouse-service.yaml

# Attendre que le pod soit prêt
kubectl rollout status deployment/clickhouse
```

### 2. Exposer le port en local
Dans un premier terminal :
```bash
kubectl port-forward svc/clickhouse 8123:8123
```

### 3. Envoyer les données de test
Dans un second terminal :
```bash
python3 send_metrics.py
```

### 4. Vérifier les données dans ClickHouse
```bash
curl -s "http://localhost:8123/?query=SELECT+*+FROM+job_metrics+FORMAT+PrettyCompact"
```

*(Note : si jamais le volume contenait déjà des données et que `init.sql` ne s'est pas relancé, tu peux créer la table manuellement avec `curl -s http://localhost:8123/ --data-binary @init.sql`.)*