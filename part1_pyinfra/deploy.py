from pyinfra import host
from pyinfra.operations import files, systemd

APP_DIR = "/opt/metrics_collector"
SCRIPT_PATH = f"{APP_DIR}/metrics_collector.py"
SERVICE_NAME = "metrics-collector.service"
SERVICE_PATH = f"/etc/systemd/system/{SERVICE_NAME}"

# Creation du repertoire applicatif
files.directory(
    name="Create app directory",
    path=APP_DIR,
    user="root",
    group="root",
    mode="755",
    _sudo=True,
)

# Deploiement du script Python
script_upload = files.put(
    name="Upload metrics_collector.py",
    src="metrics_collector.py",
    dest=SCRIPT_PATH,
    user="root",
    group="root",
    mode="755",
    _sudo=True,
)

# Deploiement du fichier unit systemd
unit_upload = files.put(
    name="Upload systemd unit",
    src="metrics-collector.service",
    dest=SERVICE_PATH,
    user="root",
    group="root",
    mode="644",
    _sudo=True,
)

# Reload daemon uniquement si le fichier .service a ete modifie
if unit_upload.changed:
    systemd.daemon_reload(
        name="Reload systemd daemon",
        _sudo=True,
    )

# Activation au boot + demarrage (ou restart si le code/unit a change)
systemd.service(
    name="Ensure metrics-collector is enabled and running",
    service=SERVICE_NAME,
    running=True,
    enabled=True,
    restarted=(script_upload.changed or unit_upload.changed),
    _sudo=True,
)