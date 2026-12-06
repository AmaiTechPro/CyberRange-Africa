FROM quay.io/frrouting/frr:10.1.1

USER root
RUN apk add --no-cache bash python3 iproute2 iputils tcpdump curl net-tools bind-tools && \
    mkdir -p /var/lib/netlab /var/run/netns

# Enable Zebra, BGP, OSPF, and Static daemons by default
RUN sed -i 's/bgpd=no/bgpd=yes/' /etc/frr/daemons && \
    sed -i 's/ospfd=no/ospfd=yes/' /etc/frr/daemons && \
    sed -i 's/staticd=no/staticd=yes/' /etc/frr/daemons

COPY cisco_shell.py /usr/local/bin/cisco_shell
RUN chmod +x /usr/local/bin/cisco_shell

CMD ["/usr/lib/frr/docker-start"]
