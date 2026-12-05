"""Server-side Hi3D API client."""
import base64
import json
import mimetypes
import os
import sys
import time
import uuid
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from backend import config

VIEWS = ("front", "back", "left", "right")
EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp")


class Hi3DError(Exception):
    pass


class Hi3DTimeout(Hi3DError):
    pass


def find_photos(palm_id: str) -> dict[str, Path] | None:
    for directory in (config.INSPECTION_DIR / palm_id, config.INSPECTION_DIR / "default"):
        views = {view: next((directory / (view + ext) for ext in EXTENSIONS
                             if (directory / (view + ext)).is_file()), None) for view in VIEWS}
        if all(views.values()):
            return views
    return None


class Hi3DClient:
    def __init__(self):
        self.token = None

    def _request(self, path, *, data=None, headers=None):
        request = Request(config.HI3D_BASE_URL + path, data=data, headers=headers or {})
        try:
            with urlopen(request, timeout=30) as response:
                result = json.load(response)
        except HTTPError as exc:
            # Hi3D's error bodies carry the same {code, msg} as its successes.
            try:
                result = json.load(exc)
            except (OSError, ValueError):
                raise Hi3DError(f"Hi3D request failed (HTTP {exc.code}).") from exc
        except (TimeoutError, URLError) as exc:
            if isinstance(exc, TimeoutError) or isinstance(getattr(exc, "reason", None), TimeoutError):
                raise Hi3DTimeout("Hi3D request timed out.") from exc
            raise Hi3DError("Hi3D request failed.") from exc
        except (OSError, ValueError) as exc:
            raise Hi3DError("Hi3D request failed.") from exc
        # The docs' own example compares the code as a string; accept 200 either way.
        if str(result.get("code")) != "200" or not isinstance(result.get("data"), dict):
            raise Hi3DError(f"Hi3D rejected the request: {result.get('msg') or 'no message'} (code {result.get('code')}).")
        return result["data"]

    def get_token(self):
        access, secret = os.getenv("HI3D_ACCESS_KEY"), os.getenv("HI3D_SECRET_KEY")
        if not access or not secret:
            raise Hi3DError("Hi3D credentials are missing.")
        basic = base64.b64encode(f"{access}:{secret}".encode()).decode()
        data = self._request("/open-api/v1/auth/token", data=b"", headers={"Authorization": f"Basic {basic}"})
        self.token = data.get("accessToken")
        if not self.token:
            raise Hi3DError("Hi3D did not return an access token.")
        return self.token

    def submit(self, views: dict[str, Path]) -> str:
        token = self.token or self.get_token()
        boundary = uuid.uuid4().hex
        chunks = []
        def field(name, value, filename=None, content_type=None):
            disposition = f'Content-Disposition: form-data; name="{name}"'
            if filename:
                disposition += f'; filename="{filename}"'
            header = f"--{boundary}\r\n{disposition}\r\n"
            if content_type:
                header += f"Content-Type: {content_type}\r\n"
            chunks.append(header.encode() + b"\r\n" + value + b"\r\n")
        for name, value in (("request_type", "3"), ("model", config.HI3D_MODEL),
                            ("resolution", config.HI3D_RESOLUTION), ("format", "2"),
                            ("multi_images_bit", "1111"), ("face", str(config.HI3D_FACE))):
            field(name, value.encode())
        try:
            for view in VIEWS:
                path = views[view]
                field("multi_images", path.read_bytes(), path.name, mimetypes.guess_type(path.name)[0] or "application/octet-stream")
        except (OSError, KeyError) as exc:
            raise Hi3DError("Inspection photos could not be read.") from exc
        chunks.append(f"--{boundary}--\r\n".encode())
        result = self._request("/open-api/v1/submit-task", data=b"".join(chunks), headers={
            "Authorization": f"Bearer {token}", "Content-Type": f"multipart/form-data; boundary={boundary}"})
        task_id = result.get("task_id")
        if not task_id:
            raise Hi3DError("Hi3D did not return a task ID.")
        return str(task_id)

    def query(self, task_id: str) -> dict:
        token = self.token or self.get_token()
        return self._request("/open-api/v1/query-task?" + urlencode({"task_id": task_id}),
                             headers={"Authorization": f"Bearer {token}"})

    def download(self, url: str, dest: Path):
        try:
            with urlopen(url, timeout=30) as response, dest.open("wb") as output:
                while chunk := response.read(1024 * 1024):
                    output.write(chunk)
        except (URLError, TimeoutError, OSError, ValueError) as exc:
            dest.unlink(missing_ok=True)
            raise Hi3DError("Hi3D model download failed.") from exc


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python -m backend.hi3d <photo_dir>")
    directory = Path(sys.argv[1])
    views = {view: next((directory / (view + ext) for ext in EXTENSIONS
                         if (directory / (view + ext)).is_file()), None) for view in VIEWS}
    if not all(views.values()):
        raise SystemExit("Four photos are required: front, back, left and right.")
    client = Hi3DClient()
    task = client.submit(views)
    deadline = time.monotonic() + config.HI3D_TIMEOUT_S
    while time.monotonic() < deadline:
        result = client.query(task)
        if result.get("state") == "success" and result.get("url"):
            client.download(result["url"], Path("twin.glb"))
            print("Saved twin.glb")
            return
        if result.get("state") == "failed":
            raise SystemExit("Hi3D generation failed.")
        time.sleep(config.HI3D_POLL_S)
    raise SystemExit("Hi3D generation timed out.")


if __name__ == "__main__":
    main()
