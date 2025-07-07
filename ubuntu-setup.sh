#!/bin/bash

MODE="full"
for arg in "$@"; do # Parse arguments for mode
    case $arg in
        --mode=*)
        MODE="${arg#*=}"
        shift
        ;;
    esac
done

echo "▶️ Beginning environment setup for CCVT installation..."
if [[ "$MODE" == "base" ]]; then
  echo "You have selected the base mode. This will install only the essential dependencies."
  echo "🔍 Looking for: Git, Docker + exts"
elif [[ "$MODE" == "full" ]]; then
  echo "You have selected the full (default) mode. This will install all dependencies including GPU support."
  echo "🔍 Looking for: Git, Docker + exts, Nuclio CLI, NVIDIA Drivers, CUDA Toolkit, NVIDIA Container Toolkit"
else
  echo "❌ Invalid mode selected. Please use --mode=base or --mode=full."
  exit 1
fi
echo "⌛ Checking for existing CCVT dependencies..."
echo ""

if ! command -v git &> /dev/null; then
  echo "🛠️ Git not found. Installing..."
  # Docker installation commands
  sudo apt-get update
  sudo apt-get install git

  # Test Git installation
  git --version
  if [ $? -eq 0 ]; then
    echo "✅ Git installed successfully."
  else
    echo "❌ Git installation failed."
    exit 1
  fi
else
    echo "✅ Git is already installed."
fi


if ! command -v docker &> /dev/null; then
  echo "🛠️ Docker not found. Installing..."
  # Docker installation commands
  sudo apt-get update
  sudo apt-get install ca-certificates curl
  sudo install -m 0755 -d /etc/apt/keyrings
  sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
  sudo chmod a+r /etc/apt/keyrings/docker.asc

  # Add the repository to Apt sources:
  echo \
    "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu \
    $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}") stable" | \
    sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
  sudo apt-get update

  # Install Docker packages
  sudo apt-get install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
  # Test Docker installation
  sudo docker run hello-world

  # Add user to docker group -> should no longer need sudo cmd
  sudo groupadd docker
  sudo usermod -aG docker $USER
  newgrp docker
  echo "✅ Docker (and extensions) installed successfully."
else
    echo "✅ Docker (and extensions) is already installed."
fi


if [[ "$MODE" == "full" ]]; then

  if ! command -v nuctl &> /dev/null; then
    echo "🛠️ Nuclio CLI not found. Installing..."
    # nuctl installation to enable CVAT AI annotation tool - serverless functions
    wget https://github.com/nuclio/nuclio/releases/download/1.13.8/nuctl-1.13.8-linux-amd64
    sudo chmod +x nuctl-1.13.8-linux-amd64

    sudo mv nuctl-1.13.8-linux-amd64 /usr/local/bin/nuctl
    echo "✅ Nuclio CLI installed successfully."
  else
    echo "✅ Nuclio CLI is already installed."
  fi

  if ! command -v nvidia-smi &> /dev/null; then
    echo "NVIDIA drivers not found. Installing..."
    # NVIDIA drivers installation commands
    sudo apt-get install -y nvidia-open
    echo "✅ NVIDIA drivers installed successfully."
  else
    echo "✅ NVIDIA drivers are already installed."
  fi

  if ! command -v nvcc &> /dev/null; then
    echo "🛠️ CUDA Toolkit not found. Installing..."
    # Nvidia CUDA Toolkit install
    wget https://developer.download.nvidia.com/compute/cuda/repos/ubuntu2204/x86_64/cuda-ubuntu2204.pin
    sudo mv cuda-ubuntu2204.pin /etc/apt/preferences.d/cuda-repository-pin-600
    wget https://developer.download.nvidia.com/compute/cuda/12.8.1/local_installers/cuda-repo-ubuntu2204-12-8-local_12.8.1-570.124.06-1_amd64.deb
    sudo dpkg -i cuda-repo-ubuntu2204-12-8-local_12.8.1-570.124.06-1_amd64.deb
    sudo cp /var/cuda-repo-ubuntu2204-12-8-local/cuda-*-keyring.gpg /usr/share/keyrings/
    sudo apt-get update
    sudo apt-get -y install cuda-toolkit-12-8

    # Add CUDA Toolkit to PATH
    echo 'export PATH=/usr/local/cuda-12.8/bin:$PATH' >> ~/.bashrc
    echo 'export LD_LIBRARY_PATH=/usr/local/cuda-12.8/lib64:$LD_LIBRARY_PATH' >> ~/.bashrc
    source ~/.bashrc
    echo "✅ CUDA Toolkit installed successfully."
  else
    echo "✅ CUDA Toolkit is already installed."
  fi

  if ! dpkg-query -W nvidia-container-toolkit &> /dev/null; then
    echo "🛠️ NVIDIA Container Toolkit not found. Installing..."
    # nvidia-container-toolkit installation to enable gpus on the docker containers
    curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey | sudo gpg --dearmor -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg \
      && curl -s -L https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list | \
        sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' | \
        sudo tee /etc/apt/sources.list.d/nvidia-container-toolkit.list

    sudo apt-get update
    sudo apt-get install -y nvidia-container-toolkit
    echo "✅ NVIDIA Container Toolkit installed successfully."
  else
    echo "✅ NVIDIA Container Toolkit is already installed."
  fi
fi
echo ""
echo "🎉 All CCVT \"$MODE\" dependencies have been installed/verified! Ending install script now."