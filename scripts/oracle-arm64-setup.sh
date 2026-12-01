#!/usr/bin/env bash
set -euo pipefail

echo "[1/4] Installing Docker Engine & Compose plugin on ARM64..."
sudo apt-get update
sudo apt-get install -y ca-certificates curl gnupg git ufw
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
sudo chmod a+r /etc/apt/keyrings/docker.gpg

echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
  $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo usermod -aG docker "$USER"

echo "[2/4] Opening HTTP (80) and HTTPS (443) in Oracle Ubuntu iptables..."
sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 80 -j ACCEPT
sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 443 -j ACCEPT
sudo netfilter-persistent save || sudo apt-get install -y iptables-persistent && sudo netfilter-persistent save

echo "[3/4] Building ARM64 lab container images..."
sudo docker build -t cyberrange/linux-ubuntu:latest ./docker/lab-images/linux-ubuntu
sudo docker build -t cyberrange/networking-frr:latest ./docker/lab-images/networking-frr
sudo docker build -t cyberrange/cyber-kali:latest ./docker/lab-images/cyber-kali
sudo docker build -t cyberrange/soc-wazuh-log:latest ./docker/lab-images/soc-wazuh-log

echo "[4/4] Creating .env and launching CyberRange Africa stack..."
if [ ! -f .env ]; then
  cp .env.example .env
  sed -i "s/replace_with_openssl_rand_hex_32/$(openssl rand -hex 32)/" .env
fi

sudo docker compose up -d --build
echo "CyberRange Africa (ARM64) is running on http://$(curl -s ifconfig.me)"