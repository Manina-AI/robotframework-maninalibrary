"""HTTP client for the Manina API (POST /v1/locate and POST /v1/act)."""
import base64
import io
import os
import time

import requests

from .version import VERSION

UA = "robotframework-maninalibrary/" + VERSION
# The server resizes to 540 px wide anyway; a full-size PNG is most of the round trip.
WIDTH = 540
JPEG_QUALITY = 85


class SignedOutError(Exception):
    ROBOT_SUPPRESS_NAME = True

    def __init__(self):
        super().__init__(
            "Manina: no API key. Set MANINA_API_KEY or import the library with api_key=... "
            "Get one at https://manina.ai/account/api-keys"
        )


class ManinaError(Exception):
    """The API answered with an error. ``status`` is the HTTP status (0 when the request did not get through)."""

    ROBOT_SUPPRESS_NAME = True
    WHY = {
        400: "the request was refused",
        401: "not signed in or the key is invalid",
        402: "out of credit: top up at https://manina.ai/account",
        413: "the screenshot is too large",
        429: "too many requests, slow down",
        503: "Manina is busy, try again",
    }

    def __init__(self, status, detail=""):
        why = self.WHY.get(status)
        super().__init__(
            "Manina API failed ({}{}){}".format(status, ": " + why if why else "", " " + detail if detail else "")
        )
        self.status = status


class Client(object):
    """Sends a PIL screenshot and returns the answer with coordinates in screenshot pixels."""

    def __init__(self, api_key=None, llm=None, session=None):
        self.api_key = api_key or os.environ.get("MANINA_API_KEY")
        if not self.api_key:
            raise SignedOutError()
        self.llm = (llm or os.environ.get("MANINA_LLM") or "https://llm.manina.ai").rstrip("/")
        self.http = session or requests.Session()

    def locate(self, shot, text, min_present):
        image, scale = shrink(shot)
        out = self._post("/v1/locate", {"image": image, "text": text, "min_present": min_present})
        return scale_back(out, scale)

    def act(self, shot, goal, plan=None, history=None, memo=None):
        image, scale = shrink(shot)
        body = {"image": image, "goal": goal}
        if plan:
            body["plan"] = plan
        else:
            body["want_plan"] = True
        if history:
            body["history"] = history
        if memo:
            body["memo"] = memo
        return scale_back(self._post("/v1/act", body), scale)

    def _post(self, path, body):
        headers = {"Authorization": "Bearer " + self.api_key, "User-Agent": UA}
        for attempt in range(4):
            try:
                res = self.http.post(self.llm + path, json=body, headers=headers, timeout=30)
            except requests.RequestException as e:
                if attempt < 3:
                    time.sleep(1)
                    continue
                raise ManinaError(0, "could not reach {}: {}".format(self.llm, e))
            if res.status_code == 503 and attempt < 3:
                time.sleep(1)
                continue
            if not res.ok:
                raise ManinaError(res.status_code, res.text[:200])
            return res.json()


def shrink(img):
    """(base64 JPEG at most WIDTH wide, factor from sent pixels back to screenshot pixels)."""
    img = img.convert("RGB")
    w, h = img.size
    scale = 1.0
    if w > WIDTH:
        scale = float(w) / WIDTH
        img = img.resize((WIDTH, int(round(h / scale))), _BOX)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=JPEG_QUALITY)
    return base64.b64encode(buf.getvalue()).decode("ascii"), scale


def scale_back(out, scale):
    """Map point/box/to_point/to_box from sent pixels back to screenshot pixels."""
    s = lambda v: int(round(v * scale))  # noqa: E731
    out = dict(out)
    for key in ("point", "to_point"):
        p = out.get(key)
        if isinstance(p, dict) and "x" in p and "y" in p:
            out[key] = {"x": s(p["x"]), "y": s(p["y"])}
    for key in ("box", "to_box"):
        b = out.get(key)
        if isinstance(b, (list, tuple)) and len(b) == 4:
            out[key] = [s(v) for v in b]
    return out


try:  # Pillow >= 9.1
    from PIL.Image import Resampling as _R

    _BOX = _R.BOX
except ImportError:  # older Pillow, e.g. on Python 3.8
    from PIL.Image import BOX as _BOX  # type: ignore
