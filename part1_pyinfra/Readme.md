# Partie 1 - Déploiement automatisé du collecteur de métriques

Ce dossier contient tout le nécessaire pour déployer un petit service HTTP `/health` sur deux serveurs Linux avec **PyInfra** et **systemd**.

## Contenu du dossier

- `metrics_collector.py` : le serveur HTTP en Python (port `8080`, route `/health`).
- `metrics-collector.service` : l'unit systemd pour gérer le cycle de vie du process.
- `hosts.py` : l'inventaire des serveurs cibles (`server1`, `server2`).
- `deploy.py` : le script PyInfra qui pousse les fichiers et gère le service.

## Choix techniques

### 1. Script Python (`metrics_collector.py`)
J'ai utilisé le module standard `http.server` plutôt que Flask. Pour un seul endpoint `/health`, ça évite d'installer des dépendances externes ou de gérer un virtualenv sur les machines cibles. Le script tourne avec le Python système.

J'ai aussi ajouté deux détails pratiques pour l'exploitation :
- Gestion propre des signaux `SIGTERM` / `SIGINT` pour éviter un arrêt brutal lors d'un `systemctl restart` ou `stop`.
- `sys.stdout.flush()` à chaque log pour voir les requêtes immédiatement dans `journalctl`.

### 2. Service systemd (`metrics-collector.service`)
- Le service tourne avec `nobody:nogroup` plutôt qu'en `root` (principe du moindre privilège).
- `Restart=always` avec `RestartSec=3` pour que le service remonte tout seul en cas de crash sans boucler trop vite.
- `PYTHONUNBUFFERED=1` pour que les logs remontent en temps réel dans `journald`.
- Les logs sont consultables via `journalctl -u metrics-collector`.

### 3. Automatisation PyInfra (`hosts.py` et `deploy.py`)
Le déploiement se veut **idempotent** :
- On crée `/opt/metrics_collector` si absent.
- On pousse le script et le fichier `.service` avec les bons droits (`755` pour le script, `644` pour l'unit).
- `daemon-reload` n'est exécuté que si le fichier `metrics-collector.service` a changé.
- Le service est activé au boot (`enabled=True`), démarré, et redémarré uniquement si le script ou l'unit ont été modifiés.

Si on relance le playbook une deuxième fois sans modification, aucun redémarrage inutile n'est déclenché.

## Mise en place et exécution

### Prérequis
- Python 3 et `pyinfra` installés sur le poste d'administration.
- Accès SSH par clé configuré sur `server1` et `server2` (avec droits `sudo`).

### Lancer le déploiement
```bash
pyinfra hosts.py deploy.py
```

*(Penser à remplacer `server1` / `server2` et `ssh_user` dans `hosts.py` selon l'environnement réel.)*

## Vérifications après déploiement

Sur l'un des serveurs cibles :

```bash
# Vérifier que le service est actif et enabled
systemctl status metrics-collector

# Consulter les logs récents
journalctl -u metrics-collector -n 20 --no-pager

# Tester l'endpoint HTTP
curl -i http://localhost:8080/health
```

Réponse attendue :
```json
{"status": "ok"}
```