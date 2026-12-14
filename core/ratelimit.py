"""Client address selection for contact-form rate limiting."""

import ipaddress

from django.conf import settings


def client_ip(request):
    """Return the visitor IP before the configured trusted proxy hops.

    Proxies should append the address of the peer that connected to them to
    X-Forwarded-For. Selecting from the right keeps client-supplied entries at
    the start of the header from overriding the address seen by a trusted proxy.
    """
    remote_addr = request.META.get("REMOTE_ADDR", "")
    forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR", "")
    proxy_count = settings.RATELIMIT_TRUSTED_PROXY_COUNT

    if not remote_addr or proxy_count < 1 or not forwarded_for:
        return remote_addr

    addresses = [address.strip() for address in forwarded_for.split(",")]
    if len(addresses) < proxy_count:
        return remote_addr

    candidate = addresses[-proxy_count]
    try:
        return str(ipaddress.ip_address(candidate))
    except ValueError:
        return remote_addr
