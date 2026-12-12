"""Builds data.json for the portfolio: GitHub repos, ShortLinkX status, Instagram stats.
Needs env: IG_USER_ID and IG_TOKEN (Instagram Graph API; Business/Creator account). GITHUB_TOKEN is optional."""
import json, os, urllib.request, datetime as dt
GH = "sainadhkoya"
def get(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "portfolio"})
    return json.load(urllib.request.urlopen(req, timeout=30))
try: old = json.load(open("data.json"))
except Exception: old = {}
H = {"User-Agent": "portfolio"}
if os.environ.get("GITHUB_TOKEN"): H["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
repos = [r for r in get(f"https://api.github.com/users/{GH}/repos?per_page=100&sort=pushed", H) if not r["fork"]]
out = {"asOf": dt.date.today().isoformat(), "ig": old.get("ig", {}), "shortlinkx": old.get("shortlinkx", {"status": "development"}),
       "repos": [{"name": r["name"], "description": r["description"], "language": r["language"], "stars": r["stargazers_count"],
                  "pushed": r["pushed_at"][:10], "url": r["html_url"]} for r in repos[:7]]}
for r, o in zip(repos[:7], out["repos"]):
    o["created"] = r["created_at"][:10]
    try: o["languages"] = get(r["languages_url"], H)
    except Exception: pass
    try:
        cs = get(f"https://api.github.com/repos/{GH}/{r['name']}/commits?per_page=30", H)
        o["commits"] = [{"message": c["commit"]["message"].split("\n")[0][:80], "date": c["commit"]["author"]["date"][:10]} for c in cs]
    except Exception: pass
slx = next((r for r in repos if r["name"].lower() == "shortlinkx"), None)
if slx and out["shortlinkx"].get("status") != "deployed":
    rel = None
    try: rel = get(f"https://api.github.com/repos/{GH}/shortlinkx/releases/latest", H)
    except Exception: pass
    # Rule: deployed once the repo has a homepage URL (set it to your live site) or a published release.
    if slx.get("homepage") or rel:
        out["shortlinkx"] = {"status": "deployed", "url": slx.get("homepage") or None,
                             "deployedOn": (rel["published_at"] if rel else slx["pushed_at"])[:10]}
uid, tok = os.environ.get("IG_USER_ID"), os.environ.get("IG_TOKEN")
if uid and tok:
    B = "https://graph.facebook.com/v21.0"
    ig = {"followers": get(f"{B}/{uid}?fields=followers_count&access_token={tok}")["followers_count"]}
    media = get(f"{B}/{uid}/media?fields=id,caption,permalink,timestamp,media_type,thumbnail_url&limit=50&access_token={tok}")["data"]
    vids = []
    for m in media:
        if m.get("media_type") != "VIDEO": continue
        try: views = get(f"{B}/{m['id']}/insights?metric=views&access_token={tok}")["data"][0]["values"][0]["value"]
        except Exception: views = None
        vids.append({"title": (m.get("caption") or "Instagram video").split("\n")[0][:80], "url": m["permalink"],
                     "thumb": m.get("thumbnail_url"), "views": views, "date": m["timestamp"][:10]})
    if vids:
        ig["latest"] = max(vids, key=lambda v: v["date"])
        counted = [v for v in vids if v["views"] is not None]
        if counted: ig["top"] = max(counted, key=lambda v: v["views"])
    since = int((dt.datetime.utcnow() - dt.timedelta(days=30)).timestamp())
    try:
        ig["monthlyViews"] = get(f"{B}/{uid}/insights?metric=views&metric_type=total_value&period=day&since={since}&access_token={tok}")["data"][0]["total_value"]["value"]
    except Exception:
        ig["monthlyViews"] = sum(v["views"] or 0 for v in vids if v["date"] >= (dt.date.today() - dt.timedelta(days=30)).isoformat())
    out["ig"] = ig
json.dump(out, open("data.json", "w"), indent=1)
