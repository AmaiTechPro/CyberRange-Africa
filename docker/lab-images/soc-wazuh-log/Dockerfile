FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    jq gawk grep sed python3 curl vim \
    && rm -rf /var/lib/apt/lists/*
RUN mkdir -p /var/log && \
    for i in $(seq 1 45); do echo "Dec  1 14:22:$i soc-gw sshd[4412]: Failed password for invalid user admin from 185.220.101.42 port 5123$i ssh2" >> /var/log/auth_sim.log; done
WORKDIR /root
CMD ["/bin/bash"]