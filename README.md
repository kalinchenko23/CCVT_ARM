# CCVT - Community Computer Vision Toolkit

CCVT is a docker based integration of open-source tools to accelerate computer vision projects. This toolkit enables exploration and refinement of datasets as well as rapid retraining of AI models. CCVT works entirely on your local machine, giving you the ability to support model fine-tuning in field environments. If you find this toolkit useful, please give it a star to help convince our leadership to maintain it!

## 1. Prerequisites

Before you begin, ensure the following software is installed on your system. Installation process may vary based on the operating system (OS):

- [**Git**](https://git-scm.com/downloads): Confirm with the `git version` command in terminal after installation.
- [**Docker**](https://docs.docker.com/get-docker/): Installing [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/) will be the easiest for **Windows** users - it also handles the `Docker Compose` installation implicitly as well. Confirm with the `docker version` command in terminal after installation.
- [**Docker Compose**](https://docs.docker.com/compose/install/): Confirm with the `docker compose version` command in terminal after installation.

If using Windows, you may use the `windows-setup.ps1` script in Powershell (run as Administrator) to install the prerequisites above. Note that you may have to restart your machine or re-login for the changes to take effect:

```powershell
.\windows-setup.ps1
```

If using Linux / WSL, you may use the `ubuntu-setup.sh` script to install the prerequisites above:

```bash
chmod +x ubuntu-setup.sh
./ubuntu-setup.sh
```

***Docker Desktop Notes***: Windows / WSL users encountering a `WSL Integration error` can go to `Docker Desktop GUI -> Settings -> Resources -> WSL Integration` and toggle the `Enable integration with addtitional distros`.

## 2. Setup

1. Clone the Repository
   Start by cloning the repository to your local machine withe the command below:

   ```bash
   git clone https://sync.git.mil/ai2c/robotics-and-autonomous-systems/tactical-machine-learning/CCVT.git

   cd CCVT
   ```

   You will be prompted to enter credentials. Use your `web.git.mil` personal access token if you already have one - if not, use the credentials below (`username: password`):

   - `experiment: EhVQHWYz4SzNbFg_Rnq5`

2. Update the `.env` file for required CCVT configuration updates.

   i. We **strongly** recommend that users mount their existing data directories to the `source` and `export` directories. This allows you to easily use existing data and retreive artifacts created in CCVT without the messiness of `git` getting in the way. The `source` directory is read-only by default to prevent accidental data deletion. The examples show the filepath to mount Windows-native directories when running CCVT from WSL.

   ```bash
   # Path to source data directory (default: read-only)
   SOURCE_DATA_PATH=/mnt/c/Users/<your-username>/Desktop/CCVT/DATA/
   # READ_ONLY_SOURCE_DATA=false #danger - uncomment to write to source directory

   # Path to export data directory (read-write)
   EXPORT_DATA_PATH=/mnt/c/Users/<your-username>/Desktop/CCVT/EXPORT/
   ```

   ii.  This section seeds a superuser account in the local CVAT, along with an initial organization and project, and provdies those credentials to fiftyOne to integrate the two applications.

   ```bash
   ### CVAT Settings
   DJANGO_SUPERUSER_USERNAME=your_username
   DJANGO_SUPERUSER_EMAIL=your_email@example.com
   DJANGO_SUPERUSER_PASSWORD=your_secure_password
   CVAT_ORG=default
   CVAT_PROJ=default
   ```

   iii. **Warning**: The container versions and FiftyOne environment variables are also stored in the .env file. Changing these may result in unexpected behavior.

## 3. Starting / Stopping CCVT

Once the repository is set up and the `.env` file is updated, build/start and stop the full toolkit with the following command from the base directory:

```bash
docker compose --profile full up -d # Start the full suite of CCVT apps

docker compose --profile full down # Stop the full suite of CCVT apps
```

***WARNING***: We assume that the machines have an NVIDIA GPU. If your machine does not have an NVIDIA GPU, you will have to run the container in CPU-only mode:

```bash
docker compose -f compose.yml -f compose.cpu.yml --profile full up -d # Main Jupyter-51 service is cpu-only

docker compose -f compose.yml -f compose.cpu.yml --profile full down
```

Running this command the first time will build the containers that host the FiftyOne app with the jupyter server, CVAT and its dependencies, and MLFlow. If you'd like to rebuild the containers later, you can add the `--build` flag in the startup command.

Note that building the containters that host the FiftyOne app can take several minutes.

If you only want to use the Fiftyone app with it's companion jupyter server, but not CVAT and MLFlow, simply take out the `--profile` flag:

```bash
docker compose up -d # Start only the Fiftyone-Jupyter container

docker compose down # Stop only the Fiftyone-Jupyter container
```

Note that the `--profile` flag used when running `compose up` must be matched for the `compose down` command to ensure that all services are terminated successfully.

---

### 3.1 Localhost Ports for Applications

After starting the toolkit, you can access the following applications on your local machine:

- **Jupyter Notebook**: Accessible at `http://localhost:8888`
- **FiftyOne Dataset Manager**: Accessible at `http://localhost:5151`
- **CVAT Annotation Tool**: Accessible at `http://localhost:8080`
- **CVAT Nuclio Dashboard**: Accessible at `http://localhost:8070`
- **MLFlow Dashboard**: Accessible at `http://localhost:5000`

---

### 3.2 Workflow

**We have a [New User Guide](shared/recipes/new_user_guide.ipynb) that walks through a simplified workflow on a [dummy dataset](https://web.git.mil/ai2c/robotics-and-autonomous-systems/tactical-machine-learning/CCVT/-/wikis/home/Datasets-for-Experiment). For the full workflow, reference the general steps and other notebooks in the `recipes` directory.**

1. Import data into fiftyone.
2. Evaluate a base model on the uploaded data.
3. Use fiftyOne to identify instances the base model performs poorly on.
4. Request annotation from CVAT of these instances
5. Use CVAT for manual annotation.
6. Pull the completed annotations back into fiftyOne.
7. Create train and val splits for model retraining.
8. Retrain model in juptyer notebook.
9. Evaluate new model to ensure improved performance.
10. Export and redeploy new model.

## 4. Advanced Features

### 4.1. CVAT AI features

You must deploy a model as a `nuclio` function in order for CVAT to use it. Examples for several model types are located in the serverless directory. These models can be run on cpu or GPU but note that GPU setups are more resource intesive and may require additional configuration of your system to support. Please refer to the [CVAT documentation](https://docs.cvat.ai/docs/administration/advanced/installation_automatic_annotation/) for addtional info.

#### Prereqs

**IMPORTANT:** In order to run the `nuclio` serverless functions, your machine must have the Nuclio CLI `nuctl` along with other NVIDIA dependencies such as `nvidia-driver`, `nvidia-container-toolkit`, and `nvidia-cuda-toolkit` installed. You can install them using the `ubuntu-setup.sh` script with the `--mode=full` flag. You can alternatively use the deployment helper scripts in the [CVAT docs](https://docs.cvat.ai/docs/administration/advanced/installation_automatic_annotation/).

***WARNING:*** Windows users are required to use WSL for the AI features due to dependency limitations.

```bash
./ubuntu-setup.sh --mode=full
```

Then, start up CCVT as you would normally.

```bash
# start CCVT with the CVAT AI Feature containers
docker compose --profile full up -d

#Stop CCVT with the CVAT AI Feature containers
docker compose --profile full down
```

Now, you can deploy specific vision models to act as AI tools with the commands below. The recommended tools to get you started are `pytorch/dschoerk/transt` and `pytorch/facebookresearch/sam`:

```bash
# navigate to CVAT serverless directory
cd components/serverless

# make the provided deployment scripts executable
chmod +x deploy_cpu.sh deploy_gpu.sh

# deploy a function to cpu or gpu. Note that the path structure is important for the scripts in the form of {model-type}/{author}/{model}.
./deploy_cpu.sh pytorch/dschoerk/transt pytorch/facebookresearch/sam
./deploy_gpu.sh pytorch/dschoerk/transt pytorch/facebookresearch/sam

# (Optional) deploy all all available functions to cpu or gpu
./deploy_cpu.sh 
./deploy_gpu.sh 
```

---

### 4.2 Multiplayer Mode: Expose CVAT to LAN for Collaborative Labelling

CCVT also supports a collaborative setup where other users can access a host's CCVT instance via the host's public IP. Set the environment variable `CVAT_HOST` to you host machine's ip address to expose the service at `http://{host_public_ip}:8080`. Note that this will prevent you from accessing the application from the localhost url.
> **IMPORTANT:** Multiplayer version should ONLY be used in a secure, private network where unauthorized parties do not have access.

```bash
# LINUX: set CVAT_HOST environment variable in terminal
export CVAT_HOST=$(ip -4 addr show eth0 | grep -oP '(?<=inet\s)\d+(\.\d+){3}') && echo $CVAT_HOST

# WSL: set CVAT_HOST environment variable in terminal to use Host machine IP
export CVAT_HOST=$(ipconfig.exe | grep "Wireless LAN" -A4 | grep "IPv4 Address" | grep -oP '\d+\.\d+\.\d+\.\d+') && echo $CVAT_HOST

# WINDOWS: set the CVAT_HOST environment variable in Windows PowerShell
$env:CVAT_HOST = (Get-NetIPAddress -AddressFamily IPv4 | `
    Where-Object { $_.InterfaceAlias -like "*Wi-Fi*" -or $_.InterfaceAlias -like "*Ethernet*" } | `
    Select-Object -ExpandProperty IPAddress | `
    Select-Object -First 1); Write-Output $env:CVAT_HOST

# Start and stop the containers as normal.
docker compose --profile full up -d
docker compose --profile full down

## To disable LAN access, delete the CVAT_HOST environment variable and restart the containers.
# LINUX/WSL
unset CVAT_HOST
# WINDOWS
Remove-Item Env:CVAT_HOST

```

---

### 4.3 FiftyOne Custom Plugins

The FiftyOne app on CCVT comes with a suite of pre-installed custom plugins, adding powerful features that can greatly enhance your workflow such as:

- Image Deduplication
- Label Attribute Editors
- Clustering Algorithms

Checkout our [wiki page](https://web.git.mil/ai2c/robotics-and-autonomous-systems/tactical-machine-learning/CCVT/-/wikis/home/Fiftyone_Plugins_Guide) for more details on the plugins.

## 5. Contributing

Check out the [developer workflow guide](https://web.git.mil/ai2c/robotics-and-autonomous-systems/tactical-machine-learning/CCVT/-/wikis/home/Repository_Workflow_Guide) if you are interested in contributing!

We invite contributions to improve this toolkit and to collectively develop better base models that can serve as a stronger starting point for all our efforts. Together, we can build a more robust community resource for advancing computer vision.

## 6. Licensing

CCVT is provided as-is, without any warranty or guarantee. While the toolkit integrates and facilitates the use of powerful open-source tools, users should validate it for their own requirements and use it at their own risk.  

All included components—**FiftyOne**, **CVAT**, and **MLflow**—retain their original licenses. Please review their respective licenses to ensure compliance:

- [FiftyOne License](https://github.com/voxel51/fiftyone/blob/main/LICENSE)  
- [CVAT License](https://github.com/openvinotoolkit/cvat/blob/develop/LICENSE)  
- [MLflow License](https://github.com/mlflow/mlflow/blob/master/LICENSE)  

By using this toolkit, you acknowledge and agree to the terms of these licenses.  
