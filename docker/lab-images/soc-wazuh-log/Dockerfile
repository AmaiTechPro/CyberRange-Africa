FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
    bash rsyslog auditd jq python3 tcpdump tshark net-tools \
    iproute2 curl vim less grep gawk \
    && rm -rf /var/lib/apt/lists/*

RUN mkdir -p /var/log/cyberrange-soc && \
    useradd -m -s /bin/bash soc_analyst && \
    echo "soc_analyst:cyberrange" | chpasswd

WORKDIR /home/soc_analyst
USER soc_analyst
CMD ["/bin/bash"]