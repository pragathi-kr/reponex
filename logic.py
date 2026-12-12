import os
import json
import time
import requests
from datetime import date, timedelta
from concurrent.futures import ThreadPoolExecutor
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from google import genai
from google.genai import types

MODEL = "gemini-3.5-flash-lite"  # use the model name that works in your Gemini test
client = genai.Client()          # reads GEMINI_API_KEY from the environment

# One shared session that retries when the network drops a connection
session = requests.Session()
session.mount("https://", HTTPAdapter(
    max_retries=Retry(total=3, backoff_factor=1, status_forcelist=[502, 503, 504])
))


# ---------- GitHub helpers ----------

def gh_headers():
    h = {"Accept": "application/vnd.github+json"}
    token = os.getenv("GITHUB_TOKEN")  # optional, raises the rate limit
    if token:
        h["Authorization"] = f"Bearer {token}"
    return h


def gh_get(url, params):
    """GET from GitHub and raise a clear error if it says no."""
    r = session.get(url, params=params, headers=gh_headers(), timeout=15)
    if r.status_code != 200:
        try:
            msg = r.json().get("message", "")
        except Exception:
            msg = r.text[:100]
        raise RuntimeError(f"GitHub {r.status_code}: {msg}")
    return r.json()


def find_repos(language, min_stars=50, limit=10):
    """Layer 1: active repos in this language that have beginner issues."""
    since = (date.today() - timedelta(days=60)).isoformat()
    q = (f"language:{language} good-first-issues:>2 stars:>{min_stars} "
         f"pushed:>{since} archived:false")
    data = gh_get(
        "https://api.github.com/search/repositories",
        {"q": q, "sort": "updated", "order": "desc", "per_page": limit},
    )
    return [{
        "repo": i["full_name"],
        "description": (i["description"] or "")[:150],
        "stars": i["stargazers_count"],
        "language": i["language"],
        "last_push": i["pushed_at"][:10],
    } for i in data.get("items", [])]


def first_beginner_issue(repo):
    """Layer 2: one open, unassigned, real issue from this repo."""
    try:
        items = gh_get(
            f"https://api.github.com/repos/{repo}/issues",
            {"labels": "good first issue", "state": "open", "per_page": 5},
        )
    except Exception as e:
        print(f"  issue fetch failed for {repo}:", e)
        return None
    for i in items:
        if "pull_request" in i or i.get("assignee"):
            continue  # skip pull requests and assigned issues
        return {
            "title": i["title"],
            "url": i["html_url"],
            "body": (i["body"] or "")[:300],
        }
    return None


def candidates_for_skill(skill, n):
    """Find repos for one skill, then fetch their issues in parallel."""
    repos = find_repos(skill)[:n]
    with ThreadPoolExecutor(max_workers=6) as pool:
        issues = list(pool.map(lambda r: first_beginner_issue(r["repo"]), repos))
    return [{**r, **i} for r, i in zip(repos, issues) if i]


# ---------- AI step ----------

MODELS = ["gemini-3.5-flash-lite", "gemini-3.5-flash"]  # tried in order


def ask_gemini(prompt):
    """Try each model twice, so a busy server (503) does not break the app."""
    last = None
    for model in MODELS:
        for attempt in range(2):
            try:
                return client.models.generate_content(
                    model=model,
                    contents=prompt,
                    config=types.GenerateContentConfig(response_mime_type="application/json"),
                )
            except Exception as e:
                last = e
                print(f"Gemini {model} attempt {attempt + 1} failed:", e)
                time.sleep(2)
    raise last


def pick_best(skills, candidates):
    """Layer 3: Gemini picks the best 3 and writes the guide."""
    prompt = f"""A beginner knows: {', '.join(skills)}.
Here are candidate GitHub repos, each with one open beginner issue (JSON):
{json.dumps(candidates)}
Pick the 3 best for this beginner, each from a different repo.
Prefer repos that are active (recent last_push), have a clear description,
and have an issue a beginner can understand in a minute.
Avoid issues that need non-programming skills such as knowing a foreign language,
or deep knowledge of the project. Prefer documentation fixes, small bugs and tests.
Return a JSON list of exactly 3 objects with these keys:
repo, url, why_it_fits (1-2 simple sentences), steps (list of 4-5 short steps:
fork the repo, find the file, make the change, open a pull request).
Use simple language. Use only repos and urls from the list above."""
    resp = ask_gemini(prompt)
    picks = json.loads(resp.text)

    # Keep only picks whose url really came from our list (no made-up links)
    valid_urls = {c["url"] for c in candidates}
    picks = [p for p in picks if isinstance(p, dict) and p.get("url") in valid_urls]
    if not picks:
        raise ValueError("Gemini returned no usable picks")
    return picks[:3]


def plain_pick(c):
    """Used if Gemini fails: still show a real issue, with generic steps."""
    return {
        "repo": c["repo"],
        "url": c["url"],
        "why_it_fits": f"A beginner-labelled issue in an active {c.get('language') or ''} project: {c['title']}",
        "steps": [
            "Fork the repository and clone it",
            "Read the issue and the CONTRIBUTING file",
            "Make the change and test it",
            "Open a pull request",
        ],
    }


# ---------- Safety net ----------
# Replace this with a real saved result once you have a good one.
FALLBACK = [
    {"repo": "example/repo",
     "url": "https://github.com/example/repo/issues/1",
     "why_it_fits": "Replace this with a real saved result.",
     "steps": ["Fork the repo", "Find the file", "Make the change",
               "Open a pull request"]},
]


# ---------- The function the server calls ----------

def get_picks(skills):
    # Fewer repos per skill when several skills are chosen, to stay fast
    per_skill = min(8, max(3, 12 // max(len(skills), 1)))

    candidates, seen = [], set()
    for s in skills:
        try:
            for c in candidates_for_skill(s, per_skill):
                if c["repo"] not in seen:
                    seen.add(c["repo"])
                    candidates.append(c)
        except Exception as e:
            print(f"search failed for {s}:", e)  # one bad skill won't stop the rest

    if not candidates:
        print("no candidates found, using FALLBACK")
        return FALLBACK

    try:
        return pick_best(skills, candidates[:12])
    except Exception as e:
        print("Gemini step failed:", e)
        return [plain_pick(c) for c in candidates[:3]]


if __name__ == "__main__":
    print(json.dumps(get_picks(["Python"]), indent=2))