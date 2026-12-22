from pathlib import Path
from urllib.parse import urlsplit
import tomllib

import pytest


ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("lockfile", ["uv.lock", ".github/docs/site/uv.lock"])
def test_lock_contains_no_credentials_temporary_tokens_or_absolute_local_sources(lockfile):
    lock = tomllib.loads((ROOT / lockfile).read_text(encoding="utf-8"))
    for package in lock["package"]:
        if "registry" in package["source"]:
            registry = urlsplit(package["source"]["registry"])
            assert registry.scheme == "https"
            assert not any((registry.username, registry.password, registry.query, registry.fragment))
        for key in ("editable", "virtual", "directory"):
            source = package["source"].get(key)
            if source is not None:
                assert not Path(source).is_absolute()
                assert ":" not in source
        artifacts = [package.get("sdist", {}), *package.get("wheels", [])]
        for artifact in artifacts:
            if "url" in artifact:
                url = urlsplit(artifact["url"])
                assert url.scheme == "https"
                assert not any((url.username, url.password, url.query, url.fragment))
