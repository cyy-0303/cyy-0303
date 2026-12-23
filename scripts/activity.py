"""Regenerate the contribution animation from the public GitHub calendar."""
import datetime
from html.parser import HTMLParser
from pathlib import Path
import sys
from urllib.request import Request, urlopen


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == "td" and "data-date" in fields and "data-level" in fields:
            day = datetime.date.fromisoformat(fields["data-date"])
            self.days[day] = int(fields["data-level"])


def render(days):
    start, end = min(days), max(days)
    if len(days) < 350 or (end - start).days + 1 != len(days):
        raise ValueError("Incomplete GitHub calendar")
    cols = (len(days) + 6) // 7
    colors = ["#2b3456", "#537494", "#54b3b1", "#77dfca", "#ffe2a2"]
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 226" width="1080" height="226">',
        f'<title>GitHub contributions from {start} to {end}</title>',
        '<rect width="1080" height="226" rx="19" fill="#111932"/>',
        '<g font-family="Consolas,monospace" font-size="17" letter-spacing="1">',
        '<text x="36" y="37" fill="#91e8e5">CONTRIBUTIONS</text>',
        f'<text x="1044" y="37" fill="#cbd1ee" text-anchor="end">{start} — {end}</text></g>',
    ]
    targets = []
    for date, level in sorted(days.items()):
        col, row = divmod((date - start).days, 7)
        x = (1080 - cols * 19) // 2 + col * 19
        y = 65 + row * 19
        parts.append(f'<rect x="{x}" y="{y}" width="15" height="15" rx="3" fill="{colors[level]}"/>')
        if level:
            targets.append((x, y))
    # Follow real active days along horizontal and vertical grid edges.
    x, y = (1080 - cols * 19) // 2, 122
    route = [(x, y)]
    for tx, ty in targets + [(x + (cols - 1) * 19, 122)]:
        while x != tx or y != ty:
            if x != tx:
                x += 19 if x < tx else -19
            else:
                y += 19 if y < ty else -19
            route.append((x, y))
    route += route[-2:0:-1]
    parts.append('<style>@media(prefers-reduced-motion:no-preference){.snake{animation:travel 28s steps(1,end) infinite}}@keyframes travel{')
    for i, (x, y) in enumerate(route):
        parts.append(f'{100*i/len(route):.3f}%{{transform:translate({x}px,{y}px)}}')
    parts.append('}</style>')
    for n in range(6, -1, -1):
        x, y = route[13-n]
        delay = -28 * (13-n) / len(route)
        parts.append(f'<g class="snake" transform="translate({x} {y})" style="animation-delay:{delay:.4f}s">')
        parts.append(f'<rect width="15" height="15" rx="4" fill="#ffb58e" opacity="{1-n*.125}"/>')
        if not n:
            parts.append('<path fill="#111932" d="M3 4h3v4H3zm6 0h3v4H9z"/>')
        parts.append('</g>')
    return "\n".join(parts + ["</svg>"])


if __name__ == "__main__":
    if len(sys.argv) > 1:
        html = Path(sys.argv[1]).read_text(encoding="utf-8")
    else:
        req = Request("https://github.com/users/cyy-0303/contributions",
                      headers={"User-Agent": "cyy-0303-profile", "Accept-Language": "en"})
        with urlopen(req, timeout=20) as res:
            html = res.read().decode()
    calendar = Calendar()
    calendar.feed(html)
    out = Path(__file__).resolve().parents[1] / "assets" / "contributions.svg"
    out.write_text(render(calendar.days), encoding="utf-8")
