FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    frr frr-pythontools iproute2 iptables iputils-ping tcpdump net-tools vim curl \
    && rm -rf /var/lib/apt/lists/*
RUN sed -i 's/ospfd=no/ospfd=yes/g' /etc/frr/daemons && \
    sed -i 's/bgpd=no/bgpd=yes/g' /etc/frr/daemons
WORKDIR /root
CMD ["/bin/bash"]