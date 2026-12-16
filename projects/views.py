from django.shortcuts import get_object_or_404, render
from django.contrib.staticfiles.storage import staticfiles_storage
from .models import Project

def projects_page(request):
    projects = Project.objects.prefetch_related("images", "videos").all()
    return render(request, "projects.html", {"projects": projects})


def project_detail(request, slug):
    project = get_object_or_404(
        Project.objects.prefetch_related("images", "videos"), slug=slug
    )
    gallery_images = project.gallery_images
    project_videos = list(project.videos.all())
    first_image = gallery_images[0] if gallery_images else None
    if project.thumbnail:
        social_image = project.thumbnail.url
    elif first_image:
        if first_image.image:
            social_image = first_image.image.url
        elif first_image.static_image:
            social_image = staticfiles_storage.url(first_image.static_image)
        else:
            social_image = first_image.image_url
    else:
        social_image = "/static/images/og-portfolio.png"
    social_image = request.build_absolute_uri(social_image)
    return render(
        request,
        "project_detail.html",
        {
            "project": project,
            "gallery_images": gallery_images,
            "project_videos": project_videos,
            "social_image": social_image,
        },
    )
