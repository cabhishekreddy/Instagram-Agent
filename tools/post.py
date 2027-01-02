"""Post the reel that is due now to Instagram (official Instagram API).

A reel is queue/<name>/reel.mp4 plus post.json:
  {"ready": true, "date": "2027-01-03", "slot": "am", "caption": "..."}
slot "am" = 11:00 India time, "pm" = 18:00. Only ready reels dated today are posted.

Usage: python tools/post.py am|pm [--dry-run]
Needs the IG_ACCESS_TOKEN secret and GitHub Pages turned on."""
import datetime, json, os, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def token():
    return os.environ.get("IG_ACCESS_TOKEN", "").strip()


def api():
    # "IG..." tokens come from Instagram Login; others ("EAA...") from Meta's Unified or Facebook login.
    return "https://graph.instagram.com" if token().startswith("IG") else "https://graph.facebook.com"

ACCOUNT = "tinydetails.decoded"
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))


def due(slot, today):
    for f in sorted((ROOT / "queue").glob("*/post.json")):
        p = json.loads(f.read_text())
        if p.get("ready") is True and p.get("date") == today and p.get("slot") == slot:
            return f.parent, p
    return None, None


def call(path, method="GET", **params):
    params["access_token"] = token()
    data = urllib.parse.urlencode(params)
    url = f"{api()}/{path}" if method == "POST" else f"{api()}/{path}?{data}"
    try:
        with urllib.request.urlopen(url, data.encode() if method == "POST" else None, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"Instagram said {e.code}: {e.read().decode()[:600]}")  # never print the URL: it has the token


def account():
    """The Instagram account ID for @ACCOUNT, or stop if the token is for something else."""
    if token().startswith("IG"):
        me = call("me", fields="user_id,username")
        found = [{"id": me["user_id"], "username": me.get("username")}]
    else:
        found, errors = [], []
        for path, fields in (("me/assigned_instagram_accounts", "id,username"),
                             ("me/accounts", "instagram_business_account{id,username}")):
            try:
                data = call(path, fields=fields).get("data", [])
            except SystemExit as e:
                errors.append(str(e.code))
                continue
            found += [x.get("instagram_business_account", x) for x in data]
            if any(x.get("username") == ACCOUNT for x in found):
                break
        if not found and errors:
            sys.exit(errors[0])
    for a in found:
        if a.get("username") == ACCOUNT:
            return a["id"]
    names = ", ".join("@" + a["username"] for a in found if a.get("username")) or "no Instagram account"
    sys.exit(f"Token can see {names}, not @{ACCOUNT}. Nothing posted.")


def video_url(name):
    owner, repo = os.environ.get("GITHUB_REPOSITORY", "cabhishekreddy/Instagram-Agent").split("/")
    return f"https://{owner}.github.io/{repo}/queue/{urllib.parse.quote(name)}/reel.mp4"


def main(slot, dry):
    today = datetime.datetime.now(IST).date().isoformat()
    folder, post = due(slot, today)
    if not folder:
        print(f"Nothing ready for {today} {slot}.")
        return
    url = video_url(folder.name)
    print("Due:", folder.name, url)
    if dry:
        return
    if not token():
        sys.exit("A reel is due but the IG_ACCESS_TOKEN secret is not set.")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=60) as r:
            kind = r.headers.get("Content-Type")
    except urllib.error.HTTPError as e:
        sys.exit(f"Video not online ({e.code}). Turn on GitHub Pages for this repo: {url}")
    if kind != "video/mp4":
        sys.exit(f"Video link is {kind}, not video/mp4")
    ig = account()
    # Never post the same reel twice, even if the run is repeated.
    recent = call(f"{ig}/media", fields="caption", limit=25).get("data", [])
    if any(m.get("caption", "").strip() == post["caption"].strip() for m in recent):
        print("Already posted. Nothing to do.")
        return
    box = call(f"{ig}/media", "POST", media_type="REELS", video_url=url, caption=post["caption"],
               is_ai_generated="true")["id"]
    for _ in range(30):
        status = call(box, fields="status_code").get("status_code")
        print("Instagram is processing:", status)
        if status == "FINISHED":
            break
        if status in ("ERROR", "EXPIRED"):
            sys.exit(f"Instagram could not process the video: {status}")
        time.sleep(20)
    else:
        sys.exit("Instagram took longer than 10 minutes. Nothing posted.")
    print("Posted:", call(f"{ig}/media_publish", "POST", creation_id=box)["id"])


if __name__ == "__main__":
    slot = sys.argv[1]
    assert slot in ("am", "pm"), "slot must be am or pm"
    main(slot, "--dry-run" in sys.argv)
