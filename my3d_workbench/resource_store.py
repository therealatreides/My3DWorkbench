"""User-editable 3D-printing resource directory stored as JSON."""
import json
import os
import shutil
from urllib.parse import urlparse

from .errors import APIError

_RESOURCE_FIELDS = ("category", "name", "url", "description")


def ensure_resource_file(data_dir, package_dir):
    """Create the editable resource file from the packaged defaults once."""
    path = os.path.join(data_dir, "resources.json")
    if not os.path.exists(path):
        shutil.copyfile(os.path.join(package_dir, "static", "resources-default.json"), path)
    return path


def load_resources(path):
    """Read and validate the user-managed directory without changing it."""
    try:
        with open(path, encoding="utf-8") as handle:
            payload = json.load(handle)
    except OSError as exc:
        raise APIError("Could not read resources.json.", 500) from exc
    except json.JSONDecodeError as exc:
        raise APIError("resources.json is not valid JSON.", 500) from exc

    resources = payload.get("resources") if isinstance(payload, dict) else None
    if not isinstance(resources, list):
        raise APIError('resources.json must contain a "resources" list.', 500)
    for index, resource in enumerate(resources, start=1):
        if not isinstance(resource, dict) or any(not isinstance(resource.get(field), str)
                                                 or not resource[field].strip()
                                                 for field in _RESOURCE_FIELDS):
            raise APIError(f"Resource {index} must have non-empty category, name, URL, and description text.", 500)
        parsed = urlparse(resource["url"])
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise APIError(f"Resource {index} has an invalid URL.", 500)
    return resources
