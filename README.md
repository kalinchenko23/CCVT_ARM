# CCVT - Community Computer Vision Toolkit
CCVT is an integration of open-source tools for computer vision projects. Designed to streamline workflows, CCVT brings together FiftyOne for dataset management, CVAT for labeling, and MLflow for model monitoring—all and whatever model training tools you'd like in a convenient Docker Compose setup.

By simplifying setup and integration, CCVT enables you to easily fine-tune models tailored to for your specific project needs. We invite contributions to improve this toolkit and to collectively develop better base models that can serve as a stronger starting point for all our efforts. Together, we can build a more robust community resource for advancing computer vision. If you find this toolkit useful, please give it a star to help convince our leadership to maintain it.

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
2. Update the `.env` File
The `.env` file contains configuration settings required for the toolkit. Specifically, this seeds a superuser account in the local CVAT and provdies those credentials to fiftyOne to integrate the two applications. Open the `.env` file in a text editor and update the following values:
   ```bash
   # Superuser credentials for CVAT
   DJANGO_SUPERUSER_USERNAME=your_username
   DJANGO_SUPERUSER_EMAIL=your_email@example.com
   DJANGO_SUPERUSER_PASSWORD=your_secure_password
   ```
3. (Optional) Create a Virtual Environment for Jupyter Notebooks
If you plan to use Jupyter Notebooks (`.ipynb` files) for data manipulation, it’s a good practice to set up a Python virtual environment:
   ```bash
   # Create and activate the virtual environment:
   python3 -m venv venv

   # Linux/macOS
   source venv/bin/activate

   # Windows
   .\venv\Scripts\activate
   ```


## Using the Toolkit
Once the repository is set up and the `.env` file is updated, build and start the toolkit with the following command from the base directory:
```bash
docker compose -f docker-compose.yml -f components/serverless/docker-compose.serverless.yml -f docker-compose.override.yml up -d
```
---
### Localhost Ports for Applications
After starting the toolkit, you can access the following applications on your local machine:

- **FiftyOne Dataset Manager**: Accessible at `http://localhost:5151`
- **CVAT Annotation Tool**: Accessible at `http://localhost:8080`
- **CVAT Nuclio Dashboard**: Accessible at `http://localhost:8090`
- **MLFlow Dashboard**: Accessible at `http://localhost:5000`
---
### Stopping the Toolkit
Stop the toolkit using the command below. Stopping via docker desktop can be unpredictable.
```bash
docker compose -f docker-compose.yml -f components/serverless/docker-compose.serverless.yml -f docker-compose.override.yml down
```
---
### Adding Data to FiftyOne
To add data to the toolkit’s FiftyOne instance, follow these steps:
1. **Place the Dataset in the Shared Directory**
   - Copy your dataset (images, videos, etc.) into the shared datasets directory. By default, this directory is located at:
     ```
     /datasets
     ```
   - Ensure the dataset is organized appropriately for import: https://docs.voxel51.com/user_guide/dataset_creation/datasets.html

2. **Update the `fiftyone-init.sh` Script**
     ```bash
     # Load datasets into app, type must be a one defined in https://docs.voxel51.com/user_guide/dataset_creation/datasets.html
    fiftyone datasets create --name Data --dataset-dir datasets/img_dir --type "fiftyone.types.ImageDirectory"
     ```
3. **Restart the Toolkit**
   - After updating the script, restart the FiftyOne container to ensure the dataset is imported:
     ```bash
     docker compose restart fiftyone
     ```
---
### Starting CVAT AI features
You must deploy a model as a nuclio function in order for CVAT to use it. Examples for several model types are located in the serverless directory. These models can be run on cpu or GPU but note that GPU setups are more resource intesive and may require additional configuration of your system to support. Please refer to the [CVAT documentation](https://docs.cvat.ai/docs/administration/advanced/installation_automatic_annotation/) for addtional info.<br>

> [!IMPORTANT]
> You must install the nuclio command line to use the provided deployment helper scripts as outlined in the [CVAT docs](https://docs.cvat.ai/docs/administration/advanced/installation_automatic_annotation/).


```bash
### Example on how to deploy functions to CVAT. 
# navigate to CVAT serverless directory
cd components/serverless

# make the provided deployment scripts executable
chmod +x deploy_cpu.sh deploy_gpu.sh

# deploy a function to cpu or gpu. Note that the path structure is important for the scripts in the form of {model-type}/{author}/{model}.
./deploy_cpu.sh onnx/WongKinYiu/yolov7
./deploy_gpu.sh onnx/WongKinYiu/yolov7

# deploy all all available functions to cpu or gpu
./deploy_cpu.sh 
./deploy_gpu.sh 
```