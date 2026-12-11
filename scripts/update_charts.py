"""Generate the profile charts from the five featured GitHub repositories."""

import json
import os
from collections import Counter
from datetime import UTC, datetime, time, timedelta
from html import escape
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen


OWNER = "kaaleksandr"
REPOSITORIES = (
    "tactikui",
    "tactik-vscode-csv-viewer",
    "pomodomer",
    "dotnetversionsgo",
    "PravScheduler",
)
ASSETS = Path(__file__).resolve().parents[1] / "assets"
ACTIVITY_DAYS = 14
LANGUAGE_COLORS = {
    "C": "#81a9ff",
    "C++": "#c0a3ff",
    "Go": "#59e1cc",
    "JavaScript": "#ffd578",
    "Other": "#586c88",
}


def github_pages(repository, endpoint, **params):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{OWNER}-profile-charts",
    }
    if token := os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"

    url = f"https://api.github.com/repos/{OWNER}/{repository}/{endpoint}"
    if params:
        url += "?" + urlencode(params)

    while url:
        with urlopen(Request(url, headers=headers), timeout=30) as response:
            yield json.load(response)
            links = response.headers.get("Link", "").split(",")
            url = next(
                (link.split(";")[0].strip(" <>") for link in links if 'rel="next"' in link),
                None,
            )


def commit_counts(start, end):
    daily_commits = [0] * (end - start).days
    seen = set()
    for repository in REPOSITORIES:
        pages = github_pages(
            repository,
            "commits",
            author=OWNER,
            since=start.isoformat(),
            until=end.isoformat(),
            per_page=100,
        )
        for page in pages:
            for commit in page:
                date = datetime.fromisoformat(commit["commit"]["committer"]["date"])
                if start <= date < end and commit["sha"] not in seen:
                    daily_commits[(date - start).days] += 1
                    seen.add(commit["sha"])
    return daily_commits


def svg(title, description, subtitle, height, elements):
    body = "\n".join(f"    {element}" for element in elements)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="760" height="{height}" viewBox="0 0 760 {height}" role="img" aria-labelledby="title description" font-family="system-ui, sans-serif">
  <title id="title">{escape(title)}</title>
  <desc id="description">{escape(description)}</desc>
  <rect x="1" y="1" width="758" height="{height - 2}" rx="16" fill="#101a2b" stroke="#334764"/>
  <g fill="#f3f7ff">
    <text x="26" y="38" font-size="24" font-weight="700">{escape(title)}</text>
    <text x="26" y="62" fill="#b9c9de" font-size="15">{escape(subtitle)}</text>
{body}
  </g>
</svg>
"""


def activity_chart(start, end, counts):
    label_end = (end - timedelta(days=1)).strftime("%b %d, %Y")
    total = sum(counts)
    elements = [
        f'<text x="734" y="38" text-anchor="end" fill="#59e1cc" font-size="24" font-weight="700">{total}</text>',
        '<text x="734" y="62" text-anchor="end" fill="#b9c9de" font-size="14">total commits</text>',
        '<path d="M26 200H734 M26 151H734 M26 102H734" stroke="#334764" fill="none"/>',
    ]
    peak = max(counts, default=0) or 1
    dates = []
    for index, count in enumerate(counts):
        date = start + timedelta(days=index)
        dates.append(f"{date:%b %d}: {count}")
        x = 26 + 708 * (index + 0.5) / len(counts)
        height = 98 * count / peak
        if count:
            elements.append(
                f'<rect x="{x - 18:.2f}" y="{200 - height:.2f}" width="36" height="{height:.2f}" rx="3" fill="#59e1cc"/>'
            )
        elements.append(
            f'<text x="{x:.2f}" y="{193 - height:.2f}" text-anchor="middle" font-size="14">{count}</text>'
        )
        elements.append(
            f'<text x="{x:.2f}" y="224" text-anchor="middle" fill="#b9c9de" font-size="12">{date:%b %d}</text>'
        )

    return svg(
        "Daily commits",
        f"Default-branch commits attributed to @{OWNER} by day in UTC. " + ", ".join(dates),
        f"Default branches of five featured projects · {len(counts)} days through {label_end} UTC",
        248,
        elements,
    )


def language_chart(repositories):
    elements = []
    descriptions = []
    for index, (repository, languages) in enumerate(repositories.items()):
        y = 93 + 34 * index
        byte_count = sum(languages.values())
        elements.append(f'<text x="26" y="{y + 5}" font-size="14">{escape(repository)}</text>')
        elements.append(f'<rect x="222" y="{y - 8}" width="365" height="16" rx="3" fill="#334764"/>')
        if not byte_count:
            elements.append(f'<text x="734" y="{y + 5}" text-anchor="end" font-size="14">No data</text>')
            descriptions.append(f"{repository}: no language data")
            continue

        breakdown = Counter()
        for language, size in languages.items():
            breakdown[language if language in LANGUAGE_COLORS else "Other"] += size
        offset = 222.0
        for language, color in LANGUAGE_COLORS.items():
            width = 365 * breakdown[language] / byte_count
            if width:
                elements.append(f'<rect x="{offset:.2f}" y="{y - 8}" width="{width:.2f}" height="16" fill="{color}"/>')
                offset += width
        top_language = max(languages, key=languages.get)
        share = languages[top_language] / byte_count
        elements.append(
            f'<text x="734" y="{y + 5}" text-anchor="end" font-size="14">{escape(top_language)} {share:.0%}</text>'
        )
        shares = ", ".join(f"{name} {size / byte_count:.1%}" for name, size in breakdown.most_common())
        descriptions.append(f"{repository}: {shares}")

    for (language, color), x in zip(LANGUAGE_COLORS.items(), (26, 93, 176, 247, 372), strict=True):
        elements.append(f'<rect x="{x}" y="263" width="12" height="12" rx="2" fill="{color}"/>')
        elements.append(f'<text x="{x + 19}" y="274" fill="#b9c9de" font-size="14">{language}</text>')

    return svg(
        "Languages by project",
        ". ".join(descriptions),
        "Share of source bytes within each repository · GitHub Linguist",
        298,
        elements,
    )


def main():
    today = datetime.now(UTC).date()
    end = datetime.combine(today, time.min, tzinfo=UTC)
    start = end - timedelta(days=ACTIVITY_DAYS)
    counts = commit_counts(start, end)
    languages = {repository: next(github_pages(repository, "languages")) for repository in REPOSITORIES}
    charts = {
        "daily-commits.svg": activity_chart(start, end, counts),
        "repository-languages.svg": language_chart(languages),
    }
    ASSETS.mkdir(exist_ok=True)
    for filename, chart in charts.items():
        (ASSETS / filename).write_text(chart, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
