#!/usr/bin/env python3
"""Admin tasks for the SESKA FEA app on Supabase. Standard library only.

Environment (never commit these):
  SUPABASE_URL          https://<project-ref>.supabase.co
  SUPABASE_SECRET_KEY   the secret (sb_secret_...) or legacy service_role key

Commands:
  allow  EMAIL [EMAIL ...]   create the auth user (confirmed) and add the email to the access list
  revoke EMAIL [EMAIL ...]   remove the email from the access list (the auth user stays, without access)
  list                       print the access list
  upload GALLERY_DIR         upload data.json, thumbs/ and verification/ from a local gallery folder
"""
from __future__ import annotations

import concurrent.futures as cf
import json
import mimetypes
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BUCKET = "seska-fea"
TABLE = "seska_fea_allowlist"


def env() -> tuple[str, str]:
    url, key = os.environ.get("SUPABASE_URL", "").rstrip("/"), os.environ.get("SUPABASE_SECRET_KEY", "")
    if not url or not key:
        sys.exit("Set SUPABASE_URL and SUPABASE_SECRET_KEY first.")
    return url, key


def call(method: str, path: str, body: bytes | None = None, headers: dict | None = None) -> tuple[int, bytes]:
    url, key = env()
    h = {"apikey": key}
    if not key.startswith("sb_secret_"):  # legacy JWT keys also go in Authorization
        h["Authorization"] = f"Bearer {key}"
    h.update(headers or {})
    req = urllib.request.Request(url + path, data=body, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def as_json(obj) -> tuple[bytes, dict]:
    return json.dumps(obj).encode(), {"Content-Type": "application/json"}


def allow(emails: list[str]) -> None:
    for email in (e.strip().lower() for e in emails):
        body, h = as_json({"email": email, "email_confirm": True})
        status, out = call("POST", "/auth/v1/admin/users", body, h)
        exists = status == 422 or b"already" in out
        if status >= 300 and not exists:
            sys.exit(f"{email}: creating the auth user failed ({status}): {out[:300]!r}")
        body, h = as_json([{"email": email}])
        h["Prefer"] = "resolution=ignore-duplicates,return=minimal"
        status, out = call("POST", f"/rest/v1/{TABLE}", body, h)
        if status >= 300:
            sys.exit(f"{email}: adding to the access list failed ({status}): {out[:300]!r}")
        print(f"allowed {email}" + (" (user already existed)" if exists else ""))


def revoke(emails: list[str]) -> None:
    for email in (e.strip().lower() for e in emails):
        q = urllib.parse.urlencode({"email": f"eq.{email}"})
        status, out = call("DELETE", f"/rest/v1/{TABLE}?{q}", headers={"Prefer": "return=minimal"})
        if status >= 300:
            sys.exit(f"{email}: revoke failed ({status}): {out[:300]!r}")
        print(f"revoked {email}")


def list_emails() -> None:
    status, out = call("GET", f"/rest/v1/{TABLE}?select=email,added_at&order=email")
    if status >= 300:
        sys.exit(f"list failed ({status}): {out[:300]!r}")
    for row in json.loads(out):
        print(row["email"], row["added_at"])


def gallery_data(gallery: Path) -> dict:
    """DATA from the gallery's index.html, with full-size paths relative to the gallery root."""
    for name in ("index.orig.html", "index.html"):
        page = gallery / name
        if page.exists():
            m = re.search(r"const DATA = (\{.*?\});\n", page.read_text(encoding="utf-8"), re.S)
            if m:
                break
    else:
        sys.exit(f"No index.html with a DATA block in {gallery}")
    data = json.loads(m.group(1))
    for it in [data["hero"], data["wide"], *[t for ts in data["tiles"].values() for t in ts]]:
        it["f"] = it["f"].removeprefix("src/")
    return data


def upload_one(gallery: Path, rel: str) -> str:
    f = gallery / rel
    ctype = mimetypes.guess_type(f.name)[0] or ("image/webp" if f.suffix == ".webp" else "application/octet-stream")
    path = urllib.parse.quote(f"/storage/v1/object/{BUCKET}/{rel}")
    status, out = call("POST", path, f.read_bytes(),
                       {"Content-Type": ctype, "x-upsert": "true", "Cache-Control": "max-age=86400"})
    if status >= 300:
        raise RuntimeError(f"{rel}: {status} {out[:200]!r}")
    return rel


def upload(gallery: Path) -> None:
    data = gallery_data(gallery)
    items = [data["hero"], data["wide"], *[t for ts in data["tiles"].values() for t in ts]]
    paths = sorted({p for it in items for p in (it["t"], it["f"])})
    missing = [p for p in paths if not (gallery / p).is_file()]
    if missing:
        sys.exit(f"{len(missing)} files are missing, e.g. {missing[:3]}")
    body, h = as_json(data)
    h.update({"x-upsert": "true", "Cache-Control": "no-cache"})
    status, out = call("POST", f"/storage/v1/object/{BUCKET}/data.json", body, h)
    if status >= 300:
        sys.exit(f"data.json upload failed ({status}): {out[:300]!r}")
    done, failed = 0, []
    with cf.ThreadPoolExecutor(max_workers=8) as pool:
        for fut in cf.as_completed([pool.submit(upload_one, gallery, p) for p in paths]):
            try:
                fut.result()
                done += 1
                if done % 50 == 0:
                    print(f"  {done}/{len(paths)}")
            except Exception as e:  # keep going; report at the end
                failed.append(str(e))
    print(f"uploaded data.json + {done}/{len(paths)} files")
    if failed:
        print("\n".join(failed[:10]))
        sys.exit(f"{len(failed)} uploads failed; run the command again (uploads overwrite).")


def main() -> None:
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        sys.exit(__doc__)
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "allow" and args:
        allow(args)
    elif cmd == "revoke" and args:
        revoke(args)
    elif cmd == "list":
        list_emails()
    elif cmd == "upload" and len(args) == 1:
        upload(Path(args[0]).expanduser())
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
