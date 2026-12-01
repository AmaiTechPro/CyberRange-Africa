FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    sudo vim nano curl jq git acl net-tools procps \
    && rm -rf /var/lib/apt/lists/*
RUN echo "API_SECRET=CR_AFRICA_2026" > /tmp/secret.conf && chmod 666 /tmp/secret.conf
WORKDIR /opt
CMD ["/bin/bash"]