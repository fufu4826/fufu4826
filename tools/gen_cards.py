#!/usr/bin/env python3
"""Make the profile's SVG cards from the GitHub API (no third-party card service).

    GH_TOKEN=... python tools/gen_cards.py fufu4826

Writes assets/cards/stats.svg, langs.svg and repo-<name>.svg for every repo
in FEATURED. Run by .github/workflows/cards.yml once a day.
"""
import html, json, os, sys, urllib.request

USER = sys.argv[1] if len(sys.argv) > 1 else "fufu4826"
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "cards")
FEATURED = ["thai-thesis-kit", "game-translate-crew", "lc-agents", "snru-thesis-docx",
            "allAR", "sakon-learning-sites-3d", "labborrow", "smartlock-esp32", "CapsLangSwitcher"]
# short card text (from each repo's own description); the repo description is used otherwise
SHORT = {
    "thai-thesis-kit": "สกิล AI ผู้ช่วยทำวิจัยและจัดรูปเล่มโครงงาน/วิทยานิพนธ์|ตั้งค่าได้ทุกมหาวิทยาลัย ได้ไฟล์ Word + PDF",
    "game-translate-crew": "สกิล AI ทีมแปลและตรวจไฟล์ภาษาเกม/มอด|พร้อม dashboard ดูความคืบหน้า",
    "lc-agents": "MCP server + skill ให้ Claude Code|ส่งงานต่อให้ Codex หรือ agy",
    "snru-thesis-docx": "สกิล AI สร้างเล่มโครงงานคอมพิวเตอร์|มรภ.สกลนคร เป็น Word + PDF",
    "allAR": "คลังภูมิปัญญาชุมชน 3D/AR|Next.js + MariaDB, Docker Compose",
    "sakon-learning-sites-3d": "เว็บแหล่งเรียนรู้และพิพิธภัณฑ์ท้องถิ่นสกลนคร|แบบ 3 มิติและ AR",
    "labborrow": "ระบบยืมอุปกรณ์ห้องปฏิบัติการเคมี (Django)",
    "smartlock-esp32": "ต้นแบบ SmartLock บน ESP32|เข้าด้วย QR, Admin PIN, แจ้งเตือนผ่าน LINE",
    "CapsLangSwitcher": "โปรแกรม Windows|เปลี่ยนปุ่ม Caps Lock เป็นปุ่มสลับภาษา",
}
SKIP_LANG = {"HTML", "CSS", "Batchfile", "Dockerfile", "Shell", "PowerShell"}

BG, FG, MUTED, ACCENT, BORDER = "#0d1117", "#e6edf3", "#8b949e", "#58a6ff", "#30363d"
FONT = "'Segoe UI','Noto Sans Thai','Leelawadee UI',Tahoma,Helvetica,Arial,sans-serif"


def gql(query, **variables):
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    req = urllib.request.Request("https://api.github.com/graphql",
                                 data=json.dumps({"query": query, "variables": variables}).encode(),
                                 headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"})
    data = json.load(urllib.request.urlopen(req))
    if "errors" in data:
        raise SystemExit(data["errors"])
    return data["data"]


Q = """query($login:String!){ user(login:$login){
  repositories(first:100, ownerAffiliations:OWNER, privacy:PUBLIC, isFork:false){ totalCount nodes{
    name description stargazerCount forkCount url
    primaryLanguage{ name color }
    languages(first:12, orderBy:{field:SIZE, direction:DESC}){ edges{ size node{ name color } } } } }
  contributionsCollection{ totalCommitContributions restrictedContributionsCount
    totalPullRequestContributions contributionCalendar{ totalContributions } } } }"""


def esc(s):
    return html.escape(s or "", quote=True)


def wrap(text, width):
    """split a description into at most 2 lines of roughly `width` characters;
    '|' in the text marks the line break explicitly"""
    if text and "|" in text:
        return text.split("|")[:2]
    words, lines, cur = [], [], ""
    for w in (text or "").split():          # Thai has no spaces: cut long runs
        while len(w) > width:
            words.append(w[:width]); w = w[width:]
        words.append(w)
    for w in words:
        if len(cur) + len(w) + 1 > width and cur:
            lines.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur: lines.append(cur)
    if len(lines) > 2:
        lines = lines[:2]; lines[1] = lines[1][: width - 1].rstrip() + "…"
    return lines


def frame(w, h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<style>text{{font-family:{FONT}}}</style>'
            f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="10" fill="{BG}" stroke="{BORDER}"/>{body}</svg>')


def stats_card(u):
    c = u["contributionsCollection"]; repos = u["repositories"]
    stars = sum(r["stargazerCount"] for r in repos["nodes"])
    rows = [("📦", "Repository สาธารณะ", repos["totalCount"]),
            ("📝", "Commit ในปีที่ผ่านมา", c["totalCommitContributions"] + c["restrictedContributionsCount"]),
            ("🔀", "Pull request ในปีที่ผ่านมา", c["totalPullRequestContributions"]),
            ("🔥", "Contribution ในปีที่ผ่านมา", c["contributionCalendar"]["totalContributions"])]
    if stars >= 10:
        rows.append(("⭐", "ดาวที่ได้รับ", stars))
    h = 58 + 32 * len(rows)
    body = f'<text x="24" y="38" fill="{ACCENT}" font-size="18" font-weight="600">สถิติบน GitHub</text>'
    for i, (icon, label, val) in enumerate(rows):
        y = 74 + 32 * i
        body += (f'<text x="24" y="{y}" fill="{FG}" font-size="14">{icon}  {esc(label)}</text>'
                 f'<text x="396" y="{y}" fill="{FG}" font-size="15" font-weight="700" text-anchor="end">{val:,}</text>')
    return frame(420, h, body)


def langs_card(u):
    size, color = {}, {}
    for r in u["repositories"]["nodes"]:
        for e in r["languages"]["edges"]:
            n = e["node"]["name"]
            if n in SKIP_LANG: continue
            size[n] = size.get(n, 0) + e["size"]; color[n] = e["node"]["color"] or MUTED
    top = sorted(size.items(), key=lambda x: -x[1])[:8]
    total = sum(s for _, s in top) or 1
    body = f'<text x="24" y="38" fill="{ACCENT}" font-size="18" font-weight="600">ภาษาที่ใช้มากที่สุด</text>'
    x = 24
    body += '<clipPath id="bar"><rect x="24" y="54" width="372" height="10" rx="5"/></clipPath><g clip-path="url(#bar)">'
    for n, s in top:
        w = 372 * s / total
        body += f'<rect x="{x:.1f}" y="54" width="{w + 0.5:.1f}" height="10" fill="{color[n]}"/>'
        x += w
    body += "</g>"
    for i, (n, s) in enumerate(top):
        cx = 24 + (i % 2) * 190; cy = 92 + (i // 2) * 26
        body += (f'<circle cx="{cx + 5}" cy="{cy - 5}" r="5" fill="{color[n]}"/>'
                 f'<text x="{cx + 16}" y="{cy}" fill="{FG}" font-size="13">{esc(n)} '
                 f'<tspan fill="{MUTED}">{100 * s / total:.1f}%</tspan></text>')
    return frame(420, 92 + 26 * ((len(top) + 1) // 2) + 6, body)


def repo_card(r):
    lang = r["primaryLanguage"] or {"name": "", "color": MUTED}
    body = (f'<text x="20" y="34" fill="{ACCENT}" font-size="16" font-weight="600">📁 {esc(r["name"])}</text>')
    for i, line in enumerate(wrap(SHORT.get(r["name"], r["description"]), 46)):
        body += f'<text x="20" y="{62 + 20 * i}" fill="{MUTED}" font-size="13">{esc(line)}</text>'
    foot = f'<circle cx="26" cy="{118}" r="6" fill="{lang["color"] or MUTED}"/>' \
           f'<text x="38" y="123" fill="{FG}" font-size="12">{esc(lang["name"])}</text>'
    if r["stargazerCount"]:
        foot += f'<text x="140" y="123" fill="{FG}" font-size="12">⭐ {r["stargazerCount"]}</text>'
    return frame(400, 140, body + foot)


def main():
    u = gql(Q, login=USER)["user"]
    os.makedirs(OUT, exist_ok=True)
    def write(name, svg):
        open(os.path.join(OUT, name), "w", encoding="utf-8").write(svg)
    write("stats.svg", stats_card(u))
    write("langs.svg", langs_card(u))
    byname = {r["name"]: r for r in u["repositories"]["nodes"]}
    for n in FEATURED:
        if n in byname:
            write(f"repo-{n}.svg", repo_card(byname[n]))
    print("cards written to", OUT)


if __name__ == "__main__":
    main()
