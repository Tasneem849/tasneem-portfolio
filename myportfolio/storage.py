from pathlib import PurePosixPath
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import cloudinary
import cloudinary.uploader
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import FileSystemStorage, Storage
from django.utils.deconstruct import deconstructible


@deconstructible
class PortfolioMediaStorage(Storage):
    """Use local files in development and Cloudinary for production uploads."""

    image_extensions = {
        ".avif", ".bmp", ".gif", ".heic", ".heif", ".ico", ".jpeg",
        ".jpg", ".png", ".tif", ".tiff", ".webp",
    }

    def __init__(self, remote_only=False):
        self.remote_only = remote_only
        self.local_storage = FileSystemStorage(
            location=settings.MEDIA_ROOT,
            base_url=settings.MEDIA_URL,
        )

    def _uses_local_storage(self):
        return settings.DEBUG and not self.remote_only

    def _resource_type(self, name):
        path = PurePosixPath(name.replace("\\", "/"))
        return "image" if path.suffix.lower() in self.image_extensions else "raw"

    def _public_id(self, name):
        path = PurePosixPath(name.replace("\\", "/"))
        if self._resource_type(name) == "image":
            return path.with_suffix("").as_posix()
        return path.as_posix()

    def _cloudinary_url(self, name):
        resource_type = self._resource_type(name)
        options = {"resource_type": resource_type, "secure": True}
        if resource_type == "image":
            options["format"] = PurePosixPath(name.replace("\\", "/")).suffix.lstrip(".")
        return cloudinary.utils.cloudinary_url(self._public_id(name), **options)[0]

    def _open(self, name, mode="rb"):
        if self._uses_local_storage():
            return self.local_storage.open(name, mode)
        request = Request(self._cloudinary_url(name))
        with urlopen(request, timeout=20) as response:
            return ContentFile(response.read(), name=name)

    def _save(self, name, content):
        if self._uses_local_storage():
            return self.local_storage.save(name, content)

        resource_type = self._resource_type(name)
        options = {
            "public_id": self._public_id(name),
            "resource_type": resource_type,
            "overwrite": True,
            "invalidate": True,
        }
        if resource_type == "image":
            options["format"] = PurePosixPath(name.replace("\\", "/")).suffix.lstrip(".")
        cloudinary.uploader.upload(content, **options)
        return name

    def delete(self, name):
        if self._uses_local_storage():
            return self.local_storage.delete(name)
        cloudinary.uploader.destroy(
            self._public_id(name),
            resource_type=self._resource_type(name),
            invalidate=True,
        )

    def exists(self, name):
        if self._uses_local_storage():
            return self.local_storage.exists(name)
        request = Request(self._cloudinary_url(name), method="HEAD")
        try:
            with urlopen(request, timeout=20) as response:
                return 200 <= response.status < 400
        except HTTPError as error:
            if error.code == 404:
                return False
            # Cloudinary Free accounts can block PDF delivery even though the
            # upload API remains available. A denied HEAD must not break the
            # admin's FileField save; treat it as unavailable so the upload can
            # proceed (the uploader uses the same public ID with overwrite=True).
            if (
                error.code in {401, 403}
                and self._resource_type(name) == "raw"
                and PurePosixPath(name.replace("\\", "/")).suffix.lower() == ".pdf"
            ):
                return False
            raise

    def listdir(self, path):
        if self._uses_local_storage():
            return self.local_storage.listdir(path)
        raise NotImplementedError("Cloudinary media folders are not listed by this storage.")

    def size(self, name):
        if self._uses_local_storage():
            return self.local_storage.size(name)
        request = Request(self._cloudinary_url(name), method="HEAD")
        with urlopen(request, timeout=20) as response:
            return int(response.headers["Content-Length"])

    def url(self, name):
        if self._uses_local_storage():
            return self.local_storage.url(name)
        return self._cloudinary_url(name)

    def path(self, name):
        if self._uses_local_storage():
            return self.local_storage.path(name)
        raise NotImplementedError("Cloudinary media files do not have a local filesystem path.")
