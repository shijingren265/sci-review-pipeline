"""Shared helpers for the sci-review-pipeline tools (stdlib only)."""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

CONTACT = os.environ.get("SCI_CONTACT_EMAIL", "")
UA = "sci-review-pipeline/1.0" + (f" (mailto:{CONTACT})" if CONTACT else "")

_last_call = {}
MAX_WAIT = 60.0   # seconds; longer Retry-After values abort instead of sleeping


def throttle(key, min_interval):
    """Sleep so that calls sharing `key` are at least `min_interval` seconds apart."""
    now = time.time()
    wait = _last_call.get(key, 0) + min_interval - now
    if wait > 0:
        time.sleep(wait)
    _last_call[key] = time.time()


def http_get(url, timeout=60, retries=3, throttle_key=None, interval=0.0, accept=None):
    """GET with retry/backoff on 429/5xx. Returns bytes."""
    headers = {"User-Agent": UA}
    if accept:
        headers["Accept"] = accept
    last = None
    for attempt in range(retries):
        if throttle_key:
            throttle(throttle_key, interval)
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (429, 500, 502, 503, 504):
                retry_after = e.headers.get("Retry-After")
                wait = float(retry_after) if retry_after and retry_after.isdigit() else 2 ** (attempt + 2)
                if wait > MAX_WAIT:
                    # Never sleep for minutes/hours silently: fail fast with the server's own message.
                    try:
                        body = e.read().decode("utf-8", "ignore")[:300]
                    except Exception:  # noqa: BLE001
                        body = ""
                    raise RuntimeError(
                        f"HTTP {e.code} from {urllib.parse.urlparse(url).netloc}: server asks to wait {int(wait)} s "
                        f"(> {int(MAX_WAIT)} s limit). {body} "
                        "For OpenAlex set OPENALEX_API_KEY (free key: https://openalex.org/settings/api).")
                time.sleep(wait)
                continue
            raise
        except (urllib.error.URLError, TimeoutError) as e:
            last = e
            time.sleep(2 ** (attempt + 1))
    raise RuntimeError(f"GET failed after {retries} tries: {url}: {last}")


def http_json(url, **kw):
    return json.loads(http_get(url, accept="application/json", **kw).decode("utf-8"))


_ARXIV_NEW = re.compile(r"(\d{4}\.\d{4,5})(v\d+)?$")
_ARXIV_OLD = re.compile(r"([a-z\-]+(?:\.[A-Z]{2})?/\d{7})(v\d+)?$")


def parse_arxiv_id(s):
    """Return (base_id, version or '') from an arXiv URL/ID, or (None, '')."""
    s = s.strip().replace("https://", "").replace("http://", "")
    s = re.sub(r"^(www\.)?arxiv\.org/(abs|pdf)/", "", s)
    s = re.sub(r"\.pdf$", "", s)
    s = re.sub(r"^arxiv:", "", s, flags=re.I)
    for rx in (_ARXIV_NEW, _ARXIV_OLD):
        m = rx.search(s)
        if m:
            return m.group(1), m.group(2) or ""
    return None, ""


def norm_title(t):
    return re.sub(r"[^a-z0-9]+", " ", t.lower()).strip()


def die(msg, code=1):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(code)
