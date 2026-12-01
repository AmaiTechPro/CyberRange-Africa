FROM quay.io/frrouting/frr:10.1.1

USER root
RUN apk add --no-cache bash iproute2 iputils tcpdump curl net-tools bind-tools

# Enable Zebra, BGP, OSPF, and Static daemons by default
RUN sed -i 's/bgpd=no/bgpd=yes/' /etc/frr/daemons && \
    sed -i 's/ospfd=no/ospfd=yes/' /etc/frr/daemons && \
    sed -i 's/staticd=no/staticd=yes/' /etc/frr/daemons

CMD ["/usr/lib/frr/docker-start"]