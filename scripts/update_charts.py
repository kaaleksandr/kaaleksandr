"""Generate the language chart from the featured GitHub repositories."""

import json
import os
from collections import Counter
from html import escape
from pathlib import Path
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
LANGUAGE_COLORS = {
    "C": "#788d49",
    "C++": "#c5aa78",
    "Go": "#49867d",
    "JavaScript": "#bd781e",
    "Other": "#929685",
}
PLOT_X = 254
PLOT_WIDTH = 340


def repository_languages(repository):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{OWNER}-profile-chart",
    }
    if token := os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"

    url = f"https://api.github.com/repos/{OWNER}/{repository}/languages"
    with urlopen(Request(url, headers=headers), timeout=30) as response:
        return json.load(response)


def language_chart(repositories):
    elements = []
    descriptions = []
    for index, (repository, languages) in enumerate(repositories.items()):
        y = 151 + 35 * index
        byte_count = sum(languages.values())
        elements.append(f'<text x="30" y="{y + 5}" font-size="15">{escape(repository)}</text>')
        elements.append(
            f'<rect x="{PLOT_X}" y="{y - 9}" width="{PLOT_WIDTH}" height="18" fill="#e4dfcd" stroke="#777e63"/>'
        )
        if not byte_count:
            elements.append(f'<text x="729" y="{y + 5}" text-anchor="end" font-size="14">No data</text>')
            descriptions.append(f"{repository}: no language data")
            continue

        breakdown = Counter()
        for language, size in languages.items():
            breakdown[language if language in LANGUAGE_COLORS else "Other"] += size

        offset = float(PLOT_X)
        for language, color in LANGUAGE_COLORS.items():
            width = PLOT_WIDTH * breakdown[language] / byte_count
            if width:
                elements.append(
                    f'<rect x="{offset:.2f}" y="{y - 9}" width="{width:.2f}" height="18" fill="{color}"/>'
                )
                offset += width

        top_language = max(languages, key=languages.get)
        share = languages[top_language] / byte_count
        elements.append(
            f'<text x="729" y="{y + 5}" text-anchor="end" fill="#6c460f" font-size="14" font-weight="700">'
            f'{escape(top_language)} {share:.0%}</text>'
        )
        shares = ", ".join(f"{name} {size / byte_count:.1%}" for name, size in breakdown.most_common())
        descriptions.append(f"{repository}: {shares}")

    for percentage in (0, 25, 50, 75, 100):
        x = PLOT_X + PLOT_WIDTH * percentage // 100
        elements.append(f'<path d="M{x} 128V309" stroke="#34412a" stroke-opacity=".24"/>')
        elements.append(
            f'<text x="{x}" y="119" text-anchor="middle" fill="#475239" font-size="12">{percentage}%</text>'
        )

    for (language, color), x in zip(LANGUAGE_COLORS.items(), (30, 94, 172, 240, 369), strict=True):
        elements.append(f'<rect x="{x}" y="341" width="12" height="12" fill="{color}" stroke="#777e63"/>')
        elements.append(f'<text x="{x + 20}" y="352" fill="#37422b" font-size="13">{language}</text>')

    body = "\n".join(f"    {element}" for element in elements)
    description = escape(". ".join(descriptions))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="760" height="380" viewBox="0 0 760 380" role="img" aria-labelledby="title description" font-family="Consolas, 'Liberation Mono', monospace">
  <title id="title">Languages by project</title>
  <desc id="description">{description}</desc>
  <defs>
    <pattern id="grid" width="19" height="19" patternUnits="userSpaceOnUse">
      <path d="M19 0H0V19" fill="none" stroke="#758060" stroke-opacity=".18"/>
    </pattern>
    <pattern id="hatch" width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="rotate(35)">
      <rect width="3" height="10" fill="#886433"/>
    </pattern>
  </defs>
  <path d="M18 1H742L759 18V362L742 379H18L1 362V18Z" fill="#f6f1e2" stroke="#777e63"/>
  <path d="M18 1H742L759 18V362L742 379H18L1 362V18Z" fill="url(#grid)"/>
  <path d="M12 35V20L20 12H49 M748 35V20L740 12H711 M12 345V360L20 368H49 M748 345V360L740 368H711" fill="none" stroke="#886433" stroke-width="2"/>
  <path d="M30 90H730 M30 324H730" fill="none" stroke="#858c73"/>
  <path d="M656 35H729V57H641Z" fill="url(#hatch)" stroke="#886433"/>
  <g fill="#252e20">
    <text x="30" y="52" font-size="25" font-weight="700" letter-spacing="2">LANGUAGES BY PROJECT</text>
    <text x="30" y="75" fill="#475239" font-size="13">Share of source bytes within each repository · GitHub Linguist</text>
    <text x="30" y="119" fill="#6c460f" font-size="12" letter-spacing="1">REPOSITORY</text>
    <text x="729" y="119" text-anchor="end" fill="#6c460f" font-size="12" letter-spacing="1">TOP LANGUAGE</text>
{body}
  </g>
</svg>
"""


def main():
    languages = {repository: repository_languages(repository) for repository in REPOSITORIES}
    ASSETS.mkdir(exist_ok=True)
    (ASSETS / "repository-languages.svg").write_text(language_chart(languages), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
