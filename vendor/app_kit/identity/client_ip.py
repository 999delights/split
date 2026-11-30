"""The visitor's address for rate limits and security events.

The app's public entry (a local proxy or tunnel) reaches the service over loopback and passes the real address in
one header (ProductConfig.client_ip_header). The header is read only from loopback (127.0.0.0/8, ::1, and their
IPv4-mapped form) and only when it is a single valid address; anyone else is counted under the address they connect
from and cannot choose it. A loopback request without the header is logged once: then every visitor shares one
rate-limit bucket, which usually means the proxy is not passing the header.
"""
import ipaddress

from flask import request

from .. import log

_warned = set()


def is_loopback(addr):
    try:
        ip = ipaddress.ip_address(addr)
    except ValueError:
        return False
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return ip.is_loopback


def client_ip(header):
    addr = request.remote_addr or ''
    if is_loopback(addr):
        forwarded = request.headers.get(header, '').strip()
        if not forwarded:
            if header not in _warned:
                _warned.add(header)
                log.line(f'[CLIENT_IP] loopback request without {header}: all visitors share one rate-limit bucket')
            return addr
        try:
            return str(ipaddress.ip_address(forwarded))
        except ValueError:
            pass
    return addr
