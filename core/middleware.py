class AdminContentSecurityPolicyMiddleware:
    """Keep Django Admin's inline scripts working under a restricted CSP."""

    ADMIN_POLICY = (
        "default-src 'self'; "
        "base-uri 'self'; "
        "object-src 'none'; "
        "form-action 'self'; "
        "frame-ancestors 'none'; "
        "frame-src 'none'; "
        "media-src 'self'; "
        "script-src 'self' 'unsafe-inline'; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' https: data:; "
        "font-src 'self' https: data:; "
        "connect-src 'self'"
    )

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if request.path == "/admin" or request.path.startswith("/admin/"):
            response.headers["Content-Security-Policy"] = self.ADMIN_POLICY
        return response
