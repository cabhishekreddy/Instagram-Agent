"""Save each recent reel's numbers to insights/latest.md and insights/history.csv.
Needs IG_ACCESS_TOKEN with the instagram_business_manage_insights permission."""
import csv, datetime, json, os, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API = "https://graph.instagram.com"
METRICS = ["views", "reach", "ig_reels_avg_watch_time", "reels_skip_rate", "likes", "comments", "shares", "saved"]


def get(path, **params):
    params["access_token"] = os.environ["IG_ACCESS_TOKEN"]
    try:
        with urllib.request.urlopen(f"{API}/{path}?{urllib.parse.urlencode(params)}", timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:  # never print the URL: it has the token
        raise RuntimeError(f"Instagram said {e.code}: {e.read().decode()[:400]}") from None


def values(media_id):
    def read(names):
        return {m["name"]: m["values"][0]["value"] for m in get(f"{media_id}/insights", metric=",".join(names))["data"]}
    try:
        return read(METRICS)
    except RuntimeError:
        out = {}
        for name in METRICS:  # one unsupported metric fails the whole request, so ask one by one
            try:
                out.update(read([name]))
            except RuntimeError as e:
                print(name, "unavailable:", e)
        return out


def main():
    if not os.environ.get("IG_ACCESS_TOKEN"):
        raise SystemExit("The IG_ACCESS_TOKEN secret is not set.")
    me = get("me", fields="user_id,username,followers_count")
    media = get(f"{me['user_id']}/media", fields="id,caption,timestamp,permalink,media_product_type", limit=30)["data"]
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    rows = []
    for m in media:
        if m.get("media_product_type") != "REELS":
            continue
        v = values(m["id"])
        if "ig_reels_avg_watch_time" in v:
            v["ig_reels_avg_watch_time"] = round(v["ig_reels_avg_watch_time"] / 1000, 1)  # ms -> s
        title = (m.get("caption") or "").split("\n")[0][:60]
        rows.append(dict(date=today, followers=me.get("followers_count"), posted=m["timestamp"][:16],
                         title=title, link=m.get("permalink"), **{k: v.get(k, "") for k in METRICS}))
    if media and rows and not any(r[k] != "" for r in rows for k in METRICS):
        raise SystemExit("No numbers came back. Check the token has the insights permission.")
    out = ROOT / "insights"
    out.mkdir(exist_ok=True)
    history = out / "history.csv"
    new = not history.exists()
    fields = ["date", "followers", "posted", "title", "link"] + METRICS
    with history.open("a", newline="") as f:
        w = csv.DictWriter(f, fields)
        if new:
            w.writeheader()
        w.writerows(rows)
    lines = [f"# @{me['username']} on {today}", "", f"Followers: {me.get('followers_count')}", ""]
    for r in rows:
        lines += [f"## {r['title'] or 'Untitled'}", f"Posted {r['posted']} UTC · [open]({r['link']})", ""]
        lines += [f"- {k}: {r[k]}" for k in METRICS if r[k] != ""] + [""]
    (out / "latest.md").write_text("\n".join(lines))
    print(f"Saved {len(rows)} reels")


if __name__ == "__main__":
    main()
