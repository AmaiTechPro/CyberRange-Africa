FROM kalilinux/kali-rolling:latest
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    nmap tshark metasploit-framework curl wget netcat-traditional python3 jq \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /root
CMD ["/bin/bash"]