FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
    bash coreutils iproute2 iputils-ping net-tools dnsutils curl wget \
    vim nano procps psmisc less grep sed gawk findutils tar gzip \
    openssh-client sudo cron systemd-sysv \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -s /bin/bash student && \
    echo "student:cyberrange" | chpasswd && \
    usermod -aG sudo student

WORKDIR /home/student
USER student
CMD ["/bin/bash"]