"""GitHub の公開データを GraphQL で読み、プロフィール画像に描く数字にまとめる。

Actions の GITHUB_TOKEN を使う。手元の個人トークンは使わない（非公開リポジトリが混ざるため）。
"""
import json
import urllib.request

API = "https://api.github.com/graphql"
QUERY = """query($login: String!, $after: String) {
  user(login: $login) {
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } }
    }
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100, after: $after) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes { stargazerCount languages(first: 20) { edges { size node { name } } } }
    }
  }
}"""
TOP = 5


class Stop(Exception):
    """作り直しを止める（何も書き換えない）"""


def fetch(login, token):
    """GraphQL の data をページごとに並べて返す"""
    if not token:
        raise Stop("GITHUB_TOKEN がありません（手元では --data を使う）")
    pages, after = [], None
    while True:
        body = json.dumps({"query": QUERY, "variables": {"login": login, "after": after}}).encode("utf-8")
        req = urllib.request.Request(API, data=body, method="POST", headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "profile-readme-builder",
        })
        with urllib.request.urlopen(req, timeout=30) as res:
            payload = json.loads(res.read())
        if payload.get("errors") or not payload.get("data"):
            raise Stop(f"GraphQL の失敗: {payload.get('errors')}")  # 失敗でも HTTP 200 で返る
        pages.append(payload["data"])
        info = payload["data"]["user"]["repositories"]["pageInfo"]
        if not info["hasNextPage"]:
            return pages
        after = info["endCursor"]


def summarize(pages, exclude):
    cc = pages[0]["user"]["contributionsCollection"]
    weeks = cc["contributionCalendar"]["weeks"]
    nodes = [node for page in pages for node in page["user"]["repositories"]["nodes"]]

    sizes = {}
    for node in nodes:
        for edge in node["languages"]["edges"]:
            name = edge["node"]["name"]
            if name not in exclude:
                sizes[name] = sizes.get(name, 0) + edge["size"]
    top = sorted(sizes.items(), key=lambda kv: (-kv[1], kv[0]))[:TOP]
    total_size = sum(size for _, size in top)

    return {
        "total": cc["contributionCalendar"]["totalContributions"],
        "weeks": [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks],
        "week_starts": [w["contributionDays"][0]["date"] for w in weeks],
        "commits": cc["totalCommitContributions"],
        "prs": cc["totalPullRequestContributions"],
        "repos": pages[0]["user"]["repositories"]["totalCount"],
        "stars": sum(node["stargazerCount"] for node in nodes),
        "langs": [{"name": name, "share": size / total_size} for name, size in top],
    }
