"""Shared helpers for the pre-literature skill (Python 3.9+, standard library only)."""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

CONTACT = os.environ.get("SCI_CONTACT_EMAIL", "")
UA = "pre-literature/1.0" + (f" (mailto:{CONTACT})" if CONTACT else "")
_last_call = {}
MAX_WAIT = 60.0  # seconds; a longer Retry-After aborts instead of sleeping for hours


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
                ra = e.headers.get("Retry-After")
                wait = float(ra) if ra and ra.isdigit() else 2 ** (attempt + 2)
                if wait > MAX_WAIT:
                    try:
                        body = e.read().decode("utf-8", "ignore")[:300]
                    except Exception:  # noqa: BLE001
                        body = ""
                    raise RuntimeError(
                        f"HTTP {e.code} from {urllib.parse.urlparse(url).netloc}: server asks to wait "
                        f"{int(wait)} s (> {int(MAX_WAIT)} s limit). {body} "
                        "For OpenAlex set OPENALEX_API_KEY (free: https://openalex.org/settings/api).")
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
    s = str(s).strip().replace("https://", "").replace("http://", "")
    s = re.sub(r"^(www\.)?arxiv\.org/(abs|pdf)/", "", s)
    s = re.sub(r"\.pdf$", "", s)
    s = re.sub(r"^arxiv:", "", s, flags=re.I)
    for rx in (_ARXIV_NEW, _ARXIV_OLD):
        m = rx.search(s)
        if m:
            return m.group(1), m.group(2) or ""
    return None, ""


def norm_text(t):
    return re.sub(r"[^a-z0-9]+", " ", str(t).lower()).strip()


def die(msg, code=1):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(code)


def md_cell(s):
    return str(s).replace("|", "\\|").replace("\n", " ").strip()


def short_authors(authors):
    if not authors:
        return "UNKNOWN"
    return authors[0] if len(authors) == 1 else f"{authors[0]} et al."


# ---------------------------------------------------------------- params file (YAML subset / JSON)
def _scalar(v):
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    low = v.lower()
    if low in ("true", "yes"):
        return True
    if low in ("false", "no"):
        return False
    if low in ("null", "none"):
        return None
    if re.fullmatch(r"-?\d+", v):
        return int(v)
    if re.fullmatch(r"-?\d+\.\d+", v):
        return float(v)
    return v


def _split_top(s):
    out, buf, depth, q = [], [], 0, None
    for ch in s:
        if q:
            buf.append(ch)
            if ch == q:
                q = None
        elif ch in "\"'":
            q = ch
            buf.append(ch)
        elif ch in "[{":
            depth += 1
            buf.append(ch)
        elif ch in "]}":
            depth -= 1
            buf.append(ch)
        elif ch == "," and depth == 0:
            out.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    if buf:
        out.append("".join(buf))
    return [x.strip() for x in out if x.strip()]


def _value(v):
    v = v.strip()
    if v.startswith("[") and v.endswith("]"):
        inner = v[1:-1].strip()
        return [_scalar(x) for x in _split_top(inner)] if inner else []
    if v.startswith("{") and v.endswith("}"):
        inner = v[1:-1].strip()
        d = {}
        for part in _split_top(inner):
            k, _, val = part.partition(":")
            d[k.strip().strip("\"'")] = _scalar(val)
        return d
    return _scalar(v)


def _strip_comment(line):
    out, q = [], None
    for ch in line:
        if q:
            out.append(ch)
            if ch == q:
                q = None
        elif ch in "\"'":
            q = ch
            out.append(ch)
        elif ch == "#":
            break
        else:
            out.append(ch)
    return "".join(out).rstrip()


def load_params(path):
    """Load params from JSON or a small YAML subset (scalars, [lists], {maps}, block lists)."""
    if not os.path.exists(path):
        die(f"params file not found: {path}")
    if path.endswith(".json"):
        return json.load(open(path, encoding="utf-8"))
    data, list_key = {}, None
    for raw in open(path, encoding="utf-8"):
        line = _strip_comment(raw.rstrip("\n"))
        if not line.strip():
            continue
        m = re.match(r"^(\s*)-\s+(.*)$", line)
        if m and list_key is not None and m.group(1):
            data[list_key].append(_scalar(m.group(2)))
            continue
        m = re.match(r"^([A-Za-z0-9_]+)\s*:\s*(.*)$", line)
        if not m:
            list_key = None
            continue
        key, val = m.group(1), m.group(2).strip()
        if val == "":
            data[key] = []
            list_key = key
        else:
            data[key] = _value(val)
            list_key = None
    return data
