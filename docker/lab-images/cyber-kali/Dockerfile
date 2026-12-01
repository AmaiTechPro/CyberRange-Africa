FROM kalilinux/kali-rolling:latest

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
    bash iproute2 iputils-ping net-tools dnsutils curl wget \
    nmap netcat-traditional tcpdump whois hydra john sqlmap \
    nikto gobuster python3 python3-pip vim nano \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -s /bin/bash analyst && \
    echo "analyst:cyberrange" | chpasswd

WORKDIR /home/analyst
USER analyst
CMD ["/bin/bash"]