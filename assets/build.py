#!/usr/bin/env python3
"""Build a Marginalia review board from a manifest.

Usage:  python3 build.py manifest.json [--state state.json]

manifest.json:
{
  "title": "Checkout Marginalia",             # page <title> (product-style name)
  "mark":  "📌 CHECKOUT · MARGINALIA",        # optional toolbar wordmark
  "out":   "marginalia.html",                 # output path (relative to manifest dir)
  "boards": [
    { "key":   "cart_desktop",                # stable id — notes are keyed to it
      "title": "Cart — desktop",              # human title (shown + used in the ledger)
      "chip":  "build 412 · Aug 24",          # provenance chip (optional)
      "caveat": "pre-copy-pass",              # optional dashed warning chip
      "image": "cart_desktop.jpg",            # path relative to manifest dir
      "phone": false }                        # true → narrow centered column
  ]
}

--state state.json  re-embeds previously saved notes (extract them from the
published artifact first; see SKILL.md). Without it the board starts empty.
Keys and coordinates are stable, so replacing a board's screenshot with a
same-aspect capture keeps existing notes aligned.
"""
import base64, html, json, mimetypes, pathlib, re, sys

TEMPLATE = pathlib.Path(__file__).parent / "template.html"
MAX_BYTES = 15_000_000   # artifact hard cap is 16MB; leave headroom
USAGE = "usage: python3 build.py manifest.json [--state state.json]"
# Keys become HTML ids and the __IMG_<key>__ replace token: keep them plain so
# no key can break an attribute or be a substring-collision with another token.
KEY_RE = re.compile(r"[A-Za-z0-9_-]+")

def check_keys(boards):
    seen = set()
    for b in boards:
        k = b.get("key")
        if not isinstance(k, str) or not KEY_RE.fullmatch(k):
            sys.exit(f"board key {k!r} must match [A-Za-z0-9_-]+")
        if k in seen:
            sys.exit(f"duplicate board key {k!r}")
        seen.add(k)

def board_html(b):
    caveat = f'<span class="caveat">{html.escape(b["caveat"])}</span>' if b.get("caveat") else ""
    chip = f'<span class="chip">{html.escape(b["chip"])}</span>' if b.get("chip") else ""
    phone = " phone" if b.get("phone") else ""
    key = html.escape(b["key"], quote=True)
    return f'''  <section class="board{phone}" id="b-{key}" data-board="{key}">
    <div class="bhead"><h2 class="board-title">{html.escape(b["title"])}</h2>{chip}{caveat}<span class="bnotes"></span></div>
    <div class="shotwrap"><img src="__IMG_{key}__" alt="{html.escape(b["title"])}"><div class="layer"></div></div>
  </section>'''

def main():
    if len(sys.argv) < 2 or sys.argv[1].startswith("--"):
        sys.exit(USAGE)
    manifest_path = pathlib.Path(sys.argv[1]).resolve()
    root = manifest_path.parent
    m = json.loads(manifest_path.read_text(encoding="utf-8"))
    check_keys(m["boards"])
    state = '{"v":1,"nextId":1,"savedAt":null,"notes":[]}'
    if "--state" in sys.argv:
        i = sys.argv.index("--state") + 1
        if i >= len(sys.argv):
            sys.exit(f"--state needs a file\n{USAGE}")
        sp = root / sys.argv[i]
        state = json.dumps(json.loads(sp.read_text(encoding="utf-8"))).replace("<", "\\u003c")

    t = TEMPLATE.read_text(encoding="utf-8")
    t = t.replace("__TITLE__", html.escape(m["title"]))
    t = t.replace("__MARK__", html.escape(m.get("mark", "\U0001F4CC " + m["title"].upper())))
    # The plain-text ledger header. Derived from the title so a published board
    # names itself in every form it can be read back as.
    t = t.replace("__LEDGER__", json.dumps(m["title"].upper())[1:-1].replace("<", "\\u003c"))
    t = t.replace("__STATE__", state)
    t = t.replace("__BOARDS__", "\n\n".join(board_html(b) for b in m["boards"]))

    for b in m["boards"]:
        p = root / b["image"]
        mime = mimetypes.guess_type(p.name)[0] or "image/jpeg"
        uri = f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()
        key = f'__IMG_{b["key"]}__'
        if key not in t:
            sys.exit(f"board key mismatch: {key}")
        t = t.replace(key, uri)
    left = [tok for tok in ("__IMG_", "__BOARDS__", "__LEDGER__") if tok in t]
    if left:
        sys.exit(f"unfilled template placeholders: {', '.join(left)}")

    if len(t) > MAX_BYTES:
        sys.exit(f"page is {len(t)} bytes > {MAX_BYTES}; compress images harder "
                 "(smaller resample width / lower jpeg quality)")
    out = root / m.get("out", "marginalia.html")
    out.write_text(t, encoding="utf-8")
    print(f"wrote {out} ({len(t)} bytes, {len(m['boards'])} boards)")

if __name__ == "__main__":
    main()
