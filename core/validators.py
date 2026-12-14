"""Validation helpers for uploaded profile documents."""

from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator


_validate_pdf_extension = FileExtensionValidator(["pdf"])


def validate_pdf_file(upload):
    """Require a PDF extension and a PDF header for newly uploaded files."""
    _validate_pdf_extension(upload)

    # Existing media fields may point to a remote Cloudinary asset. Its file
    # contents are not part of the upload request, so validate the extension
    # there and inspect the actual bytes only for a new upload.
    if getattr(upload, "_committed", False):
        return

    try:
        position = upload.tell()
        upload.seek(0)
        header = upload.read(1024)
    except (AttributeError, OSError, ValueError) as exc:
        raise ValidationError("Upload a valid PDF file.", code="invalid_pdf") from exc
    finally:
        try:
            upload.seek(position)
        except (UnboundLocalError, AttributeError, OSError, ValueError):
            pass

    if b"%PDF-" not in header:
        raise ValidationError("Upload a valid PDF file.", code="invalid_pdf")
