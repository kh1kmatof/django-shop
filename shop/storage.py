"""Media storage for hosts with a read-only disk (Vercel).

Images that ship with the repository are collected into static files and served
by the CDN. Images uploaded later from the dashboard are kept in the database.
"""
import mimetypes
import uuid
from pathlib import PurePosixPath

from django.core.files.base import ContentFile
from django.core.files.storage import Storage
from django.http import Http404, HttpResponse
from django.templatetags.static import static
from django.urls import reverse
from django.utils.deconstruct import deconstructible

UPLOAD_PREFIX = 'uploads/'


@deconstructible
class DatabaseStorage(Storage):
    @property
    def files(self):
        from .models import StoredFile
        return StoredFile.objects

    def _save(self, name, content):
        suffix = PurePosixPath(name).suffix.lower()
        name = f'{UPLOAD_PREFIX}{uuid.uuid4().hex}{suffix}'
        content.seek(0)
        self.files.create(name=name, content=content.read())
        return name

    def _open(self, name, mode='rb'):
        stored = self.files.filter(name=name).first()
        if stored is None:
            raise FileNotFoundError(name)
        return ContentFile(bytes(stored.content), name=name)

    def exists(self, name):
        return self.files.filter(name=name).exists()

    def delete(self, name):
        self.files.filter(name=name).delete()

    def url(self, name):
        if name.startswith(UPLOAD_PREFIX):
            return reverse('stored_file', args=[name.removeprefix(UPLOAD_PREFIX)])
        return static(f'media/{name}')


def stored_file(request, name):
    from .models import StoredFile

    stored = StoredFile.objects.filter(name=UPLOAD_PREFIX + name).first()
    if stored is None:
        raise Http404
    content_type = mimetypes.guess_type(name)[0] or 'application/octet-stream'
    response = HttpResponse(bytes(stored.content), content_type=content_type)
    # Every upload gets a new name, so browsers and the CDN may keep it forever.
    response['Cache-Control'] = 'public, max-age=31536000, s-maxage=31536000, immutable'
    return response
