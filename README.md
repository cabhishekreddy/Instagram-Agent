# Instagram-Agent

Posts reels to @tinydetails.decoded at **11:00 and 18:00 India time**, and builds the voice and sound track from a script.

## Set up once (all from a phone browser)
1. **Instagram:** Settings → Account type and tools → switch to a professional (Creator) account.
2. **Meta app:** at developers.facebook.com create an app with the use case "Manage messaging and content on Instagram". Customize it: add the permissions `instagram_business_content_publish` and (for insights) `instagram_business_manage_insights`. Add @tinydetails.decoded as an Instagram Tester under App roles, accept the invite in Instagram, then under "API setup with Instagram login" add the account and generate the token. Posting to your own account needs no app review.
   Newer apps show "API setup with Unified login" instead. Then add `instagram_basic`, `instagram_content_publish` and `instagram_manage_insights`; the token starts with `EAA`, which also works.
3. **Secret:** this repo → Settings → Secrets and variables → Actions → New repository secret. Name `IG_ACCESS_TOKEN`, value = the token. Never put the token in a file or a chat.
4. **Video hosting:** Settings → Pages → Deploy from a branch → `main`, folder `/ (root)` → Save.

The token lasts 60 days. Generate a new one and update the secret before then.

## Reel insights (optional)
When generating the token, also allow `instagram_business_manage_insights`. Then add a repository **variable** (same Settings page as secrets, Variables tab) named `COLLECT_INSIGHTS` with value `true`.
Every day at 20:30 India time the numbers are saved to `insights/latest.md` and `insights/history.csv`. Ask Claude in chat to read them.
Because this repo is public, **anyone can see these numbers**.

## Queue a reel
`queue/<name>/reel.mp4` plus `queue/<name>/post.json`:

    {"ready": true, "date": "2027-01-03", "slot": "am", "caption": "..."}

Nothing is posted unless `ready` is true and the date is today. `am` = 11:00, `pm` = 18:00.
GitHub may start a scheduled run some minutes late. It pauses schedules after 60 days without repo activity.

## Write a reel
`reels/<name>/script.json` (see `reels/blimp`). Every script follows four beats: **stakes, question, head fake, re-hook**.
Facts only, 45 seconds or longer. Actions tab → **Build audio** → Run workflow; download the `audio` file when it finishes.

- Voice: Supertonic 3, male voice 5 (OpenRAIL-M model licence). Label reels as AI voice.
- Sounds: [earshot](https://github.com/Leonxlnx/earshot) (MIT), made by code.
- Video scenes are still made by Claude in chat; this repo does not generate them.

This repo is public: anything in it, including queued videos, can be seen before it is posted.
