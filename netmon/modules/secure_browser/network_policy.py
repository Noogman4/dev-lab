"""Destination rules for the slirp uplink in a private browser namespace."""

from ipaddress import collapse_addresses, ip_interface, ip_network
import json
import socket
import subprocess

IP = "/usr/sbin/ip"
NFT = "/usr/sbin/nft"
SLIRP_DNS = "10.0.2.3"
SLIRP_INTERFACE = "tap0"

# Special-use destinations such as private, shared, link-local, transition,
# multicast and broadcast networks. IPv6 additionally requires global unicast.
_BLOCKED_V4 = (
    "0.0.0.0/8",
    "10.0.0.0/8",
    "100.64.0.0/10",
    "127.0.0.0/8",
    "169.254.0.0/16",
    "172.16.0.0/12",
    "192.0.0.0/24",
    "192.0.2.0/24",
    "192.31.196.0/24",
    "192.88.99.0/24",
    "192.175.48.0/24",
    "192.168.0.0/16",
    "198.18.0.0/15",
    "198.51.100.0/24",
    "203.0.113.0/24",
    "224.0.0.0/3",
)
_BLOCKED_V6 = ("2001::/23", "2001:db8::/32", "2002::/16", "3fff::/20")
_NETWORK_GROUPS = 0x10 | 0x100 | 0x40 | 0x400  # IPv4/IPv6 address and route groups


def host_network_monitor():
    """Subscribe before taking the address and route snapshot."""
    monitor = socket.socket(socket.AF_NETLINK, socket.SOCK_RAW, socket.NETLINK_ROUTE)
    try:
        monitor.bind((0, _NETWORK_GROUPS))
    except OSError:
        monitor.close()
        raise
    return monitor


def _ip_snapshot(arguments, env, timeout):
    snapshot = subprocess.run(
        [IP, "-j", *arguments],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
        timeout=timeout,
    )
    return json.loads(snapshot.stdout)


def _routed_networks(routes, default):
    by_uplink = {}
    for route in routes:
        destination = route.get("dst", "default")
        if destination == "default" or route.get("type", "unicast") != "unicast":
            continue
        network = ip_network(destination)
        if not network.prefixlen:
            continue
        key = (route.get("table", "main"), route.get("dev"), route.get("metric"))
        by_uplink.setdefault(key, set()).add(network)
    for networks in by_uplink.values():
        # VPNs can express a default route as complementary prefixes. Keep
        # these uplinks usable, but block the more specific routes within them.
        if any(default.subnet_of(net) for net in collapse_addresses(networks)):
            broad = {
                network
                for network in networks
                if network.overlaps(default)
                and not any(parent in networks for parent in _supernets(network))
            }
            if any(default.subnet_of(net) for net in collapse_addresses(broad)):
                networks = networks - broad
        yield from networks


def _supernets(network):
    while network.prefixlen:
        network = network.supernet()
        yield network


def host_networks(env, timeout):
    addresses = [
        ip_interface(f"{address['local']}/{address['prefixlen']}").network
        for interface in _ip_snapshot(("address", "show"), env, timeout)
        for address in interface["addr_info"]
        if address["family"] in {"inet", "inet6"}
    ]
    for family, default in (("-4", "0.0.0.0/0"), ("-6", "2000::/3")):
        routes = _ip_snapshot((family, "route", "show", "table", "all"), env, timeout)
        addresses.extend(_routed_networks(routes, ip_network(default)))
    return addresses


def ruleset(host_networks):
    blocked = {
        4: [ip_network(cidr) for cidr in _BLOCKED_V4],
        6: [ip_network(cidr) for cidr in _BLOCKED_V6],
    }
    for network in host_networks:
        blocked[network.version].append(network)
    ipv4, ipv6 = (
        ", ".join(str(net) for net in collapse_addresses(blocked[version]))
        for version in (4, 6)
    )
    return f"""table inet netmon_browser {{
    chain output {{
        type filter hook output priority filter; policy drop;
        oifname "lo" accept
        oifname "{SLIRP_INTERFACE}" ip daddr {SLIRP_DNS} meta l4proto {{ tcp, udp }} th dport 53 accept
        oifname "{SLIRP_INTERFACE}" ip daddr != {{ {ipv4} }} accept
        oifname "{SLIRP_INTERFACE}" ip6 daddr 2000::/3 ip6 daddr != {{ {ipv6} }} accept
    }}
}}
"""
