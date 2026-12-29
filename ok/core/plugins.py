"""Plugin entry points and release downloads; no UI toolkit dependencies."""

import hashlib
import importlib
import json
import os
import re
import sys
import tempfile
import time
import types
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote, urlparse

from ok.core.script_packager import MAX_ARCHIVE_SIZE, inspect_script_archive
from ok.util.logger import Logger
from ok.util.version import compare_versions

logger = Logger.get_logger(__name__)

PLUGIN_SOURCE_FILE = '.ok-plugin-source.json'
_GITHUB_USER_AGENT = 'ok-ww'
_RETRYABLE_STATUS = frozenset({403, 429, 500, 502, 503, 504})
_API_TIMEOUT = (6, 12)
_WEB_TIMEOUT = (6, 15)
_DOWNLOAD_TIMEOUT = (10, 30)
# Cache whichever route worked last per host (False = system proxy/env, True = direct).
# api.github.com and github.com can have opposite reachability on split-proxy networks.
_prefer_direct_by_host = {}


def _requests():
    # Imported on first use: requests costs ~50ms at startup and only GitHub calls need it.
    import requests
    return requests


def _github_headers(accept=None):
    headers = {'User-Agent': _GITHUB_USER_AGENT}
    if accept:
        headers['Accept'] = accept
    return headers


def _has_system_proxy():
    try:
        proxies = urllib.request.getproxies()
        return bool(proxies.get('https') or proxies.get('http'))
    except Exception:
        return False


def _route_candidates(host):
    if not _has_system_proxy():
        return (False, False)
    prefer_direct = _prefer_direct_by_host.get(host, False)
    return (True, False) if prefer_direct else (False, True)


def _is_retryable_status(status_code):
    return status_code in _RETRYABLE_STATUS


def _is_retryable_error(error, requests_mod):
    if isinstance(error, requests_mod.HTTPError):
        response = getattr(error, 'response', None)
        return response is not None and _is_retryable_status(response.status_code)
    return isinstance(error, (
        requests_mod.ConnectionError,
        requests_mod.Timeout,
        requests_mod.exceptions.ChunkedEncodingError,
        requests_mod.exceptions.SSLError,
    ))


def _request_with_fallback(method, url, *, session=None, stream=False, timeout=_API_TIMEOUT,
                           headers=None, params=None, allow_redirects=True):
    """Execute a GitHub HTTP call, retrying across system-proxy and direct routes per host.

    If a caller passes an explicit ``session``, call it directly without changing
    routing or caching behavior.
    """
    if session is not None:
        response = getattr(session, method)(
            url, params=params, headers=headers, stream=stream, timeout=timeout,
            allow_redirects=allow_redirects,
        )
        if allow_redirects or response.status_code >= 400:
            response.raise_for_status()
        return response

    requests_mod = _requests()
    host = urlparse(url).netloc.lower()
    routes = _route_candidates(host)
    # Build (direct, is_transient_retry) attempts so a single TCP reset (10054) on the
    # preferred route gets one quick retry before switching away, while still falling back.
    has_proxy = _has_system_proxy()
    attempts = [(direct, False) for direct in routes]
    if has_proxy:
        attempts.append((routes[0], True))
    last_error = None
    for index, (direct, is_extra_retry) in enumerate(attempts):
        route_name = 'direct' if direct else 'proxy'
        proxies = {'http': None, 'https': None} if direct else None
        response = None
        try:
            response = getattr(requests_mod, method)(
                url,
                params=params,
                headers=headers,
                stream=stream,
                timeout=timeout,
                proxies=proxies,
                allow_redirects=allow_redirects,
            )
            if _is_retryable_status(response.status_code) and index + 1 < len(attempts):
                status = response.status_code
                response.close()
                if attempts[index + 1][1]:
                    raise requests_mod.HTTPError(f'{status} Error', response=response)
                next_name = 'direct' if attempts[index + 1][0] else 'proxy'
                logger.warning(f'GitHub request HTTP {status} via {route_name}, retrying via {next_name}: {url}')
                continue
            if allow_redirects or response.status_code >= 400:
                response.raise_for_status()
            if has_proxy:
                _prefer_direct_by_host[host] = direct
            return response
        except Exception as error:
            if response is not None:
                response.close()
            last_error = error
            if (index + 1 < len(attempts) and _is_retryable_error(error, requests_mod)
                    and not (attempts[index + 1][1] and isinstance(error, requests_mod.HTTPError))):
                next_name = 'direct' if attempts[index + 1][0] else 'proxy'
                if is_extra_retry:
                    time.sleep(0.3)
                logger.warning(
                    f'GitHub request failed via {route_name} ({type(error).__name__}: {error}), '
                    f'retrying via {next_name}: {url}'
                )
                continue
            raise
    raise last_error


def import_plugin_class(folder, entry):
    """Isolate declared entry modules while allowing package-relative imports."""
    folder = str(Path(folder).resolve())
    namespace = '_ok_plugin_' + hashlib.sha256(folder.encode()).hexdigest()[:16]
    if namespace not in sys.modules:
        package = types.ModuleType(namespace)
        package.__path__ = [folder]
        sys.modules[namespace] = package
    module = importlib.import_module(f'{namespace}.{entry[0]}')
    return getattr(module, entry[1])


def forget_plugin_modules(folder):
    folder = Path(folder).resolve()
    namespace = '_ok_plugin_' + hashlib.sha256(str(folder).encode()).hexdigest()[:16]
    for name, module in tuple(sys.modules.items()):
        source = getattr(module, '__file__', None)
        if (name == namespace or name.startswith(namespace + '.')
                or source and Path(source).resolve().is_relative_to(folder)):
            sys.modules.pop(name, None)
    importlib.invalidate_caches()


def github_repository(value):
    value = value.strip().rstrip('/')
    if '://' not in value:
        value = 'https://github.com/' + value
    parsed = urlparse(value)
    parts = parsed.path.strip('/').split('/')
    if (parsed.scheme != 'https' or parsed.netloc.lower() != 'github.com'
            or len(parts) != 2 or any(not part or part in {'.', '..'} for part in parts)
            or parsed.query or parsed.fragment):
        raise ValueError('Enter a GitHub repository URL or owner/repository')
    owner, repository = parts
    repository = repository.removesuffix('.git')
    if not repository or any(not (c.isalnum() or c in '-_.') for c in owner + repository):
        raise ValueError('Invalid GitHub repository')
    return owner, repository


def _sort_assets(assets):
    assets.sort(key=lambda asset: (not asset['name'].lower().endswith('.okscript'), asset['name']))
    return assets


def _assets_from_expanded_html(owner, name, tag, html):
    prefix = f'/{owner}/{name}/releases/download/'
    pattern = re.compile(r'href="(' + re.escape(prefix) + r'[^"]+)"', re.IGNORECASE)
    assets = []
    seen = set()
    for href in pattern.findall(html or ''):
        if href in seen:
            continue
        seen.add(href)
        filename = unquote(href.rsplit('/', 1)[-1].split('?', 1)[0])
        if not filename.lower().endswith(('.okscript', '.zip')):
            continue
        assets.append({
            'name': filename,
            'url': 'https://github.com' + href,
            'tag': tag,
            'repository': f'{owner}/{name}',
        })
    return _sort_assets(assets)


def _github_release_assets_via_web(owner, name):
    """Fallback via github.com release pages (immune to api.github.com 403 rate limits)."""
    headers = _github_headers('text/html')
    tags = []
    response = _request_with_fallback(
        'get',
        f'https://github.com/{owner}/{name}/releases/latest',
        headers=headers,
        timeout=_WEB_TIMEOUT,
        allow_redirects=False,
    )
    try:
        location = response.headers.get('Location', '') if response.status_code in (301, 302, 303, 307, 308) else ''
    finally:
        response.close()
    if '/releases/tag/' in location:
        tags.append(unquote(location.rsplit('/releases/tag/', 1)[1].split('?', 1)[0].split('#', 1)[0]))
    if not tags:
        rel_resp = _request_with_fallback(
            'get',
            f'https://github.com/{owner}/{name}/releases',
            headers=headers,
            timeout=_WEB_TIMEOUT,
        )
        try:
            html = rel_resp.text
        finally:
            rel_resp.close()
        tag_pat = re.compile(
            r'href="/' + re.escape(owner) + '/' + re.escape(name) + r'/releases/tag/([^"?#]+)"',
            re.IGNORECASE,
        )
        seen = set()
        for raw_tag in tag_pat.findall(html or ''):
            tag = unquote(raw_tag)
            if tag not in seen:
                seen.add(tag)
                tags.append(tag)
                if len(tags) >= 5:
                    break
    for tag in tags:
        ea_resp = _request_with_fallback(
            'get',
            f'https://github.com/{owner}/{name}/releases/expanded_assets/{tag}',
            headers=headers,
            timeout=_WEB_TIMEOUT,
        )
        try:
            assets = _assets_from_expanded_html(owner, name, tag, ea_resp.text)
        finally:
            ea_resp.close()
        if assets:
            return assets
    raise ValueError('No .zip or .okscript release assets found in this repository')


def github_release_assets(repository, session=None):
    """Find uploaded plugin archives, preferring a stable published release."""
    owner, name = github_repository(repository)
    try:
        response = _request_with_fallback(
            'get',
            f'https://api.github.com/repos/{owner}/{name}/releases',
            session=session,
            params={'per_page': 20},
            headers=_github_headers('application/vnd.github+json'),
            timeout=_API_TIMEOUT,
        )
        try:
            releases = response.json()
        finally:
            response.close()
    except Exception as error:
        if session is not None:
            raise
        requests_mod = _requests()
        if not _is_retryable_error(error, requests_mod):
            raise
        logger.warning(
            f'GitHub API unavailable for {owner}/{name} ({type(error).__name__}: {error}), '
            f'falling back to github.com release page'
        )
        return _github_release_assets_via_web(owner, name)
    if not isinstance(releases, list):
        raise ValueError('GitHub did not return a release list')
    candidates = []
    for release in releases:
        if release.get('draft'):
            continue
        assets = []
        for asset in release.get('assets', []):
            filename = asset.get('name', '')
            if not filename.lower().endswith(('.okscript', '.zip')):
                continue
            if asset.get('size', 0) > MAX_ARCHIVE_SIZE:
                continue
            assets.append({
                'name': filename,
                'url': asset['browser_download_url'],
                'tag': release.get('tag_name', ''),
                'repository': f'{owner}/{name}',
            })
        if assets:
            candidates.append((bool(release.get('prerelease')), _sort_assets(assets)))
    if not candidates:
        raise ValueError('No .zip or .okscript release assets found in this repository')
    return next((assets for prerelease, assets in candidates if not prerelease), candidates[0][1])


@dataclass
class PreparedPlugin:
    path: str
    manifest: dict
    temporary: object = None
    source: dict | None = None

    def close(self):
        if self.temporary is not None:
            self.temporary.cleanup()
            self.temporary = None


def prepare_local_plugin(path):
    return PreparedPlugin(os.fspath(path), inspect_script_archive(path))


def github_asset_source(asset):
    repository = asset.get('repository') or '/'.join(urlparse(asset['url']).path.strip('/').split('/')[:2])
    owner, name = github_repository(repository)
    return {'repository': f'{owner}/{name}', 'tag': asset.get('tag', ''), 'asset_name': asset['name']}


def read_plugin_source(folder):
    try:
        source = json.loads((Path(folder) / PLUGIN_SOURCE_FILE).read_text(encoding='utf-8'))
        owner, name = github_repository(source['repository'])
        if not all(isinstance(source.get(key, ''), str) for key in ('tag', 'asset_name')):
            return None
        return {**source, 'repository': f'{owner}/{name}'}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


def write_plugin_source(folder, source):
    path = Path(folder) / PLUGIN_SOURCE_FILE
    if source is None:
        # A locally installed archive does not inherit a previous repository,
        # or repository metadata supplied by the package itself.
        path.unlink(missing_ok=True)
    else:
        path.write_text(json.dumps(source, indent=2), encoding='utf-8')


def newer_plugin_version(candidate, installed):
    try:
        return compare_versions(candidate, installed) > 0
    except ValueError as error:
        raise ValueError(f'Cannot compare plugin versions: {installed!r}, {candidate!r}') from error


def plugin_update_assets(entry, session=None):
    source = read_plugin_source(entry['folder'])
    if source is None:
        return []
    assets = github_release_assets(source['repository'], session)
    installed = entry.get('version') or source['tag']
    return [asset for asset in assets if newer_plugin_version(asset['tag'], installed)]


def download_plugin(asset, session=None):
    url = asset['url']
    parsed = urlparse(url)
    host = parsed.netloc.lower()
    if parsed.scheme != 'https' or host != 'github.com':
        raise ValueError('Invalid GitHub release download URL')
    temporary = tempfile.TemporaryDirectory(prefix='ok-plugin-')
    path = Path(temporary.name) / ('plugin' + Path(asset['name']).suffix.lower())
    headers = _github_headers()
    has_proxy = False if session is not None else _has_system_proxy()
    if session is not None:
        attempts = ((None, False),)
    else:
        routes = _route_candidates(host)
        attempts = tuple((direct, False) for direct in routes) + (((routes[0], True),) if has_proxy else ())
    requests_mod = None if session is not None else _requests()
    try:
        last_error = None
        for index, (direct, is_extra_retry) in enumerate(attempts):
            route_name = 'session' if direct is None else ('direct' if direct else 'proxy')
            response = None
            try:
                if session is not None:
                    response = session.get(url, stream=True, timeout=_DOWNLOAD_TIMEOUT)
                    response.raise_for_status()
                else:
                    proxies = {'http': None, 'https': None} if direct else None
                    response = requests_mod.get(url, stream=True, headers=headers, timeout=_DOWNLOAD_TIMEOUT,
                                                proxies=proxies)
                    if _is_retryable_status(response.status_code) and index + 1 < len(attempts):
                        status = response.status_code
                        response.close()
                        next_name = 'direct' if attempts[index + 1][0] else 'proxy'
                        logger.warning(f'Plugin download HTTP {status} via {route_name}, retrying via {next_name}: {url}')
                        continue
                    response.raise_for_status()
                if int(response.headers.get('Content-Length', 0) or 0) > MAX_ARCHIVE_SIZE:
                    raise ValueError('Plugin download is too large')
                size = 0
                with path.open('wb') as output:
                    for chunk in response.iter_content(chunk_size=64 * 1024):
                        size += len(chunk)
                        if size > MAX_ARCHIVE_SIZE:
                            raise ValueError('Plugin download is too large')
                        output.write(chunk)
                if session is None and has_proxy:
                    _prefer_direct_by_host[host] = direct
                last_error = None
                break
            except Exception as error:
                last_error = error
                if (session is None and index + 1 < len(attempts)
                        and _is_retryable_error(error, requests_mod)):
                    next_name = 'direct' if attempts[index + 1][0] else 'proxy'
                    if is_extra_retry:
                        time.sleep(0.3)
                    logger.warning(
                        f'Plugin download failed via {route_name} ({type(error).__name__}: {error}), '
                        f'retrying via {next_name}: {url}'
                    )
                    continue
                raise
            finally:
                if response is not None:
                    response.close()
        if last_error is not None:
            raise last_error
        return PreparedPlugin(str(path), inspect_script_archive(path), temporary, github_asset_source(asset))
    except Exception:
        temporary.cleanup()
        raise
