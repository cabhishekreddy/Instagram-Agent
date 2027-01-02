"""Check the Instagram token and the video links without posting anything."""
import urllib.request
import json
import post


def main():
    if not post.token():
        raise SystemExit("The IG_ACCESS_TOKEN secret is not set.")
    ig = post.account()
    post.call(f"{ig}/content_publishing_limit")  # fails without the publishing permission
    for f in sorted((post.ROOT / "queue").glob("*/post.json")):
        if json.loads(f.read_text()).get("ready") is True:
            url = post.video_url(f.parent.name)
            try:
                with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=60) as r:
                    kind = r.headers.get("Content-Type")
            except OSError as e:
                raise SystemExit(f"Video not online: {url} ({e})")
            if kind != "video/mp4":
                raise SystemExit(f"{url} is {kind}, not video/mp4")
    print("::notice::Setup is OK: token, account, publishing permission and video links.")


if __name__ == "__main__":
    try:
        main()
    except SystemExit as e:  # shows the reason on the run page
        print("::error::" + str(e.code).replace("\n", " "))
        raise SystemExit(1)
