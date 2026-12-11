"""Documentation checks: links resolve, every page is indexed, the API page matches the code.

Zero dependencies. The route list comes from a subprocess pointed at a throwaway
database, so this module never touches the real inventory.
"""
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
DOCS = os.path.join(ROOT, "docs")


def _markdown_files():
    found = [os.path.join(ROOT, "README.md"), os.path.join(ROOT, "AGENTS.md")]
    for folder, _dirs, files in os.walk(DOCS):
        found += [os.path.join(folder, f) for f in files if f.endswith(".md")]
    return sorted(found)


def _read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def _without_code(text):
    text = re.sub(r"^```.*?^```", "", text, flags=re.S | re.M)
    return re.sub(r"`[^`\n]*`", "", text)


def _slug(heading):
    """GitHub's heading anchor: lowercase, drop punctuation, spaces become hyphens."""
    heading = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading)       # [text](url) -> text
    heading = re.sub(r"[`*_~]", "", heading).strip().lower()
    return re.sub(r"[^\w\- ]", "", heading).replace(" ", "-")


def _anchors(path):
    seen, anchors = {}, set()
    for line in _without_code(_read(path)).splitlines():
        match = re.match(r"^#{1,6}\s+(.*?)\s*#*$", line)
        if match:
            base = _slug(match.group(1))
            count = seen.get(base, 0)
            seen[base] = count + 1
            anchors.add(base if count == 0 else f"{base}-{count}")
    return anchors


def test_01_every_relative_link_and_anchor_resolves():
    problems = []
    for path in _markdown_files():
        text = _without_code(_read(path))
        targets = re.findall(r"\[[^\]]*\]\(([^)\s]+)\)", text) + re.findall(r'<img[^>]*\ssrc="([^"]+)"', text)
        for target in targets:
            if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I):          # http:, https:, mailto:
                continue
            file_part, _, anchor = target.partition("#")
            dest = path if not file_part else os.path.normpath(os.path.join(os.path.dirname(path), file_part))
            rel = os.path.relpath(path, ROOT)
            if not os.path.exists(dest):
                problems.append(f"{rel}: missing file {target}")
            elif anchor and dest.endswith(".md") and anchor not in _anchors(dest):
                problems.append(f"{rel}: no heading #{anchor} in {os.path.relpath(dest, ROOT)}")
    assert not problems, "\n".join(problems)


def test_02_every_docs_page_is_linked_from_the_readme():
    readme = _read(os.path.join(ROOT, "README.md"))
    linked = {os.path.normpath(t.partition("#")[0]) for t in re.findall(r"\]\(([^)\s]+)\)", readme)}
    pages = [os.path.relpath(p, ROOT) for p in _markdown_files() if p.startswith(DOCS)]
    missing = [p for p in pages if os.path.normpath(p) not in linked]
    assert not missing, f"README.md does not link to: {missing}"


def _code_routes():
    code = (
        "import json,sys\n"
        "sys.path.insert(0, sys.argv[1])\n"
        "from my3d_workbench import create_app\n"
        "rules = [(m, r.rule) for r in create_app().url_map.iter_rules() "
        "for m in r.methods if m in ('GET','POST','PUT','DELETE') and r.rule.startswith('/api/')]\n"
        "print(json.dumps(rules))\n")
    scratch = tempfile.mkdtemp(prefix="spool-docs-")
    env = dict(os.environ, MY3DWORKBENCH_DB=os.path.join(scratch, "docs.db"),
               MY3DWORKBENCH_UPLOADS=os.path.join(scratch, "uploads"))
    env.pop("SEED_DEMO", None)
    out = subprocess.run([sys.executable, "-c", code, ROOT], env=env, capture_output=True,
                         text=True, timeout=60, check=True).stdout
    return {(method, re.sub(r"<(?:int|string|path):[^>]+>", "<id>", rule)) for method, rule in json.loads(out)}


def test_03_api_page_documents_exactly_the_routes_the_app_serves():
    documented = {(m, p.split("?")[0]) for m, p in
                  re.findall(r"^\| (GET|POST|PUT|DELETE) \| `(/api/[^`]+)`", _read(os.path.join(DOCS, "api.md")), re.M)}
    served = _code_routes()
    assert served - documented == set(), f"routes missing from docs/api.md: {sorted(served - documented)}"
    assert documented - served == set(), f"docs/api.md lists routes that do not exist: {sorted(documented - served)}"


def test_04_every_screenshot_is_used_by_some_page():
    shots = os.path.join(DOCS, "images", "screens")
    used = " ".join(_read(path) for path in _markdown_files())
    unused = [name for name in sorted(os.listdir(shots)) if name.endswith(".png") and name not in used]
    assert not unused, f"screenshots not referenced by any page: {unused}"
