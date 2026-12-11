"""Local-network guard: only local clients may reach the app.

The app has no authentication — reaching it means full read/write (see the
docs/security.md). So the server refuses any client
whose source IP is not on the local network: loopback (127.0.0.0/8, ::1),
RFC 1918 private ranges (10/8, 172.16/12, 192.168/16), IPv6 ULA (fc00::/7)
and link-local (169.254/16, fe80::/10) are allowed; everything else — public
/ globally-routable addresses, TEST-NET ranges, multicast, broadcast,
unparseable values — is a 403. This stays in effect even if someone
port-forwards the port to the internet: the connection arrives, the request
is rejected, nothing is read or written.

Pure (stdlib only) like cost.py — ``is_local_address`` takes one IP string
and returns a bool, so it is trivially testable; ``install(app)`` is the
thin Flask adapter that applies it to every request.
"""
import ipaddress

#: The only source ranges the app accepts — an explicit allow-list. (We do
#: NOT lean on ``is_private``/``is_global``: across Python versions those
#: flags also cover CGNAT, documentation (TEST-NET) and broadcast ranges,
#: so the accept/deny decision would be version-dependent.)
_LOCAL_NETWORKS = tuple(
    ipaddress.ip_network(n) for n in (
        # loopback
        "127.0.0.0/8",   "::1/128",
        # RFC 1918 (IPv4)
        "10.0.0.0/8",    "172.16.0.0/12",   "192.168.0.0/16",
        # link-local
        "169.254.0.0/16", "fe80::/10",
        # IPv6 unique-local addresses
        "fc00::/7",
    )
)


def is_local_address(remote_ip):
    """True if ``remote_ip`` is in one of the local-network ranges above."""
    if not isinstance(remote_ip, str):
        return False
    try:
        addr = ipaddress.ip_address(remote_ip.strip())
    except ValueError:
        return False                                   # unparseable = denied
    if addr.version == 6 and addr.ipv4_mapped is not None:
        addr = addr.ipv4_mapped                        # ::ffff:192.168.1.5
    return any(net.version == addr.version and addr in net
               for net in _LOCAL_NETWORKS)


def install(app):
    """Attach a ``before_request`` hook that 403s every non-local client."""
    from flask import request

    @app.before_request
    def _local_network_only():
        if not is_local_address(request.remote_addr):
            return (
                {"error": "Access denied: only clients on the local network "
                          "(private or loopback addresses) may connect."},
                403,
            )
