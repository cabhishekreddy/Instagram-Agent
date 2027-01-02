"""Post the reel that is due now to Instagram (official Instagram API).

A reel is queue/<name>/reel.mp4 plus post.json:
  {"ready": true, "date": "2027-01-03", "slot": "am", "caption": "..."}
slot "am" = 11:00 India time, "pm" = 18:00. Only ready reels dated today are posted.

Usage: python tools/post.py am|pm [--dry-run]
Needs the IG_ACCESS_TOKEN secret and GitHub Pages turned on."""
import datetime, json, os, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API = "https://graph.instagram.com"
ACCOUNT = "tinydetails.decoded"
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))


def due(slot, today):
    for f in sorted((ROOT / "queue").glob("*/post.json")):
        p = json.loads(f.read_text())
        if p.get("ready") is True and p.get("date") == today and p.get("slot") == slot:
            return f.parent, p
    return None, None


def call(path, method="GET", **params):
    params["access_token"] = os.environ["IG_ACCESS_TOKEN"]
    data = urllib.parse.urlencode(params)
    url = f"{API}/{path}" if method == "POST" else f"{API}/{path}?{data}"
    try:
        with urllib.request.urlopen(url, data.encode() if method == "POST" else None, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"Instagram said {e.code}: {e.read().decode()[:600]}")  # never print the URL: it has the token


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
    if not os.environ.get("IG_ACCESS_TOKEN"):
        sys.exit("A reel is due but the IG_ACCESS_TOKEN secret is not set.")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=60) as r:
            kind = r.headers.get("Content-Type")
    except urllib.error.HTTPError as e:
        sys.exit(f"Video not online ({e.code}). Turn on GitHub Pages for this repo: {url}")
    if kind != "video/mp4":
        sys.exit(f"Video link is {kind}, not video/mp4")
    me = call("me", fields="user_id,username")
    if me.get("username") != ACCOUNT:
        sys.exit(f"Token is for @{me.get('username')}, not @{ACCOUNT}. Nothing posted.")
    ig = me["user_id"]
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
