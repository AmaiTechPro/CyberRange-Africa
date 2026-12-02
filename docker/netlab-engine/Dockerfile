FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
    frr frr-pythontools \
    iproute2 iputils-ping traceroute mtr-tiny net-tools ethtool \
    bridge-utils vlan iptables nftables conntrack \
    dnsmasq keepalived strongswan lldpd tcpdump curl jq \
    openssh-server python3 python3-pip ca-certificates \
    && mkdir -p /run/sshd /var/lib/netlab /var/run/netns /etc/frr \
    && rm -rf /var/lib/apt/lists/*

COPY topology_boot.py /usr/local/bin/topology_boot.py
COPY cisco_shell.py /usr/local/bin/cisco_shell
RUN chmod +x /usr/local/bin/topology_boot.py /usr/local/bin/cisco_shell

CMD ["/bin/bash", "-c", "/usr/local/bin/topology_boot.py && exec tail -f /dev/null"]
