# CCVT - Community Computer Vision Toolkit

CCVT is a docker based integration of open-source tools intended to accelrate computer vision projects. This toolkit enables you easily explore and refine your datasets and use them to rapidly retrain your AI models. CCVT works entirely on your local machine once setup, giving you the ability to support model fine tuning in field environments.

We invite contributions to improve this toolkit and to collectively develop better base models that can serve as a stronger starting point for all our efforts. Together, we can build a more robust community resource for advancing computer vision. If you find this toolkit useful, please give it a star to help convince our leadership to maintain it.

**Disclaimer:**  
CCVT is provided as-is, without any warranty or guarantee. While the toolkit integrates and facilitates the use of powerful open-source tools, users should validate it for their own requirements and use it at their own risk.  

All included components—**FiftyOne**, **CVAT**, and **MLflow**—retain their original licenses. Please review their respective licenses to ensure compliance:

- [FiftyOne License](https://github.com/voxel51/fiftyone/blob/main/LICENSE)  
- [CVAT License](https://github.com/openvinotoolkit/cvat/blob/develop/LICENSE)  
- [MLflow License](https://github.com/mlflow/mlflow/blob/master/LICENSE)  

By using this toolkit, you acknowledge and agree to the terms of these licenses.  

## Prerequisites

Before you begin, ensure the following software is installed on your system:

- **Docker**: [Install Docker](https://docs.docker.com/get-docker/)
- **Docker Compose**: [Install Docker Compose](https://docs.docker.com/compose/install/)

## Setup

1. Clone the Repository
   Start by cloning the repository to your local machine:

   ```bash
   git clone https://sync.git.mil/ai2c/robotics-and-autonomous-systems/tactical-machine-learning/CCVT.git

   cd CCVT
   ```

2. Update the `.env` File. The `.env` file contains configuration settings required for the toolkit.

   i. [Optional] Mount source and export data directories. This allows you to easily use an existing directory of data in CCVT as the source directory and a export directory to easily retreive artifacts created in CCVT. The source directory is read-only by default to prevent accidental data deletion. The examples show the filepath to connect directories located on a windows desktop when running CCVT from WSL.

   ```bash
   # Path to source data directory (default: read-only)
   SOURCE_DATA_PATH=/mnt/c/Users/<your-username>/Desktop/CCVT/DATA/
   # READ_ONLY_SOURCE_DATA=false #danger - uncomment to write to source directory

   # Path to export data directory (read-write)
   EXPORT_DATA_PATH=/mnt/c/Users/<your-username>/Desktop/CCVT/EXPORT/
   ```

   ii.  This seeds a superuser account in the local CVAT, along with an initial organization and project, and provdies those credentials to fiftyOne to integrate the two applications. Open the `.env` file in a text editor and update the following values:

   ```bash
   # Superuser credentials for CVAT
   DJANGO_SUPERUSER_USERNAME=your_username
   DJANGO_SUPERUSER_EMAIL=your_email@example.com
   DJANGO_SUPERUSER_PASSWORD=your_secure_password
   CVAT_ORG=default
   CVAT_PROJ=default
   ```

   iii. [warning] The container versions and fiftyOne environment variables are also stored in the .env file. Changing these may result in unexpected behavior.

## Using the Toolkit

Once the repository is set up and the `.env` file is updated, build and start the full toolkit with the following command from the base directory:

```bash
docker compose --profile full up -d
```

The first time this command is run it will build the container that hosts the fiftyOne app and the jupyter server. If you'd like to rebuild the container later, you can use the "--build command". These two services are coupled because some features of fiftyOne must be used in code.

If you only want to use the Fiftyone app with it's companion jupyter server, but not CVAT and MLFlow, simply take out the `--profile` flag:

```bash
docker compose up -d
```

---

### Localhost Ports for Applications

After starting the toolkit, you can access the following applications on your local machine:

- **Jupyter Notebook**: Accessible at `http://localhost:8888`
- **FiftyOne Dataset Manager**: Accessible at `http://localhost:5151`
- **CVAT Annotation Tool**: Accessible at `http://localhost:8080`
- **CVAT Nuclio Dashboard**: Accessible at `http://localhost:8070`
- **MLFlow Dashboard**: Accessible at `http://localhost:5000`

---

### Stopping the Toolkit

Stop the toolkit using the command below. Stopping via docker desktop can be unpredictable.

```bash
docker compose --profile full down
```

If you started the service without the `--profile` flag, match the flag in the `down` command as well:

```bash
docker compose down
```

---

### Workflow

**The basic workflow of CCVT is as follow:**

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

---

## Advanced CVAT Features

### Expose CVAT to LAN for Collaborative Labelling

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
docker compose up -d
docker compose down

## To disable LAN access, delete the CVAT_HOST environment variable and restart the containers.
# LINUX/WSL
unset CVAT_HOST
# WINDOWS
Remove-Item Env:CVAT_HOST

```

### CVAT AI features

You must deploy a model as a nuclio function in order for CVAT to use it. Examples for several model types are located in the serverless directory. These models can be run on cpu or GPU but note that GPU setups are more resource intesive and may require additional configuration of your system to support. Please refer to the [CVAT documentation](https://docs.cvat.ai/docs/administration/advanced/installation_automatic_annotation/) for addtional info.

#### Prereqs

**IMPORTANT:** In order to run the `nuclio` serverless functions, your machine must have the Nuclio CLI `nuctl` as well as `nvidia-container-toolkit` along with other NVIDIA dependencies such as `nvidia-driver` and `cuda-toolkit` installed. You can install them using the `ubuntu-setup.sh` script (which also includes a fresh `docker` installation with the assumption that the installation is on a clean instance).You can alternatively use the provided deployment helper scripts as outlined in the [CVAT docs](https://docs.cvat.ai/docs/administration/advanced/installation_automatic_annotation/).:

```bash
./ubuntu-setup.sh
```

After the script completes running, you should be able to run the following command with the same version:

```bash
nuctl version
Client version:
"Label: 1.13.8, Git commit: 8fd12af2f058bad7fe9a69ad6c2d7ce7c3dce25d, OS: linux, Arch: amd64, Go version: go1.21.7"
```

Now, you can start up CCVT as you would normally.

```bash
# start CCVT with the CVAT AI Feature containers
docker compose --profile full up -d

#Stop CCVT with the CVAT AI Feature containers
docker compose --profile full down
```

Now, you can deploy specific vision models to act as AI tools with the commands below. The recommended tools to get you started are `pytorch/dschoerk/transt` and `pytorch/facebookresearch/sam`:

```bash
### Example on how to deploy functions to CVAT. 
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

### FiftyOne Custom Plugins

The FiftyOne instance on CCVT comes with a suite of pre-installed custom plugins that add powerful features that can greatly enhance your workflow such as:

- Image Deduplication
- Label Attribute Editors
- Clustering Algorithms

Checkout the [wiki page](https://web.git.mil/ai2c/robotics-and-autonomous-systems/tactical-machine-learning/CCVT/-/wikis/home/Fiftyone_Plugins_Guide) for more details.
