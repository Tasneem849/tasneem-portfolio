from .models import Profile


def site_profile(request):
    """Make the portfolio profile available to every public page template."""
    if request.path.startswith("/admin/"):
        return {}

    if not hasattr(request, "_portfolio_profile"):
        request._portfolio_profile = Profile.objects.first()
    return {"profile": request._portfolio_profile}
