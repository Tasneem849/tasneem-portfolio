from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError

from myportfolio.storage import PortfolioMediaStorage


class Command(BaseCommand):
    help = "Copy existing files from MEDIA_ROOT to Cloudinary, keeping their names."

    def handle(self, *args, **options):
        media_root = Path(settings.MEDIA_ROOT)
        if not media_root.is_dir():
            raise CommandError(f"Media directory does not exist: {media_root}")

        storage = PortfolioMediaStorage(remote_only=True)
        media_files = sorted(path for path in media_root.rglob("*") if path.is_file())
        if not media_files:
            self.stdout.write("No local media files found.")
            return

        uploaded = 0
        skipped = 0
        for local_path in media_files:
            name = local_path.relative_to(media_root).as_posix()
            if storage.exists(name):
                skipped += 1
                self.stdout.write(f"Already in Cloudinary: {name}")
                continue

            with local_path.open("rb") as source:
                storage.save(name, File(source, name=name))
            uploaded += 1
            self.stdout.write(f"Uploaded: {name}")

        self.stdout.write(self.style.SUCCESS(
            f"Media sync complete. Uploaded {uploaded}; skipped {skipped}."
        ))
