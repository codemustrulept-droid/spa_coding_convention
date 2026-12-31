#!/usr/bin/env python3
"""
lint_convention.py — mechanical enforcement of CONVENTION.md v3.0

Usage:
    python3 lint_convention.py [root] [--strict-js]

    --strict-js   also require tokens on function-scope declarations
                  (parameters stay exempt either way)

Exit codes:
    0  every project complies
    1  at least one error
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

# ── the grammar (keep in sync with CONVENTION.md §4) ───────────────────────

SNAKE = r"[a-z0-9]+(?:_[a-z0-9]+)*"   # one name grammar, every domain

CSS_DOMAINS = ("cssCLASS", "cssID", "cssVAR")
JS_DOMAINS = ("jsCONST", "jsVAR", "jsFUNC", "jsMETHOD", "jsPROP", "jsCLASS")

CSS_TOKEN = re.compile(rf"^_(?:{'|'.join(CSS_DOMAINS)})_{SNAKE}_$")
JS_TOKEN = re.compile(rf"^_(?:{'|'.join(JS_DOMAINS)})_{SNAKE}_$")
ANY_TOKEN = re.compile(rf"^_(?:{'|'.join(CSS_DOMAINS + JS_DOMAINS)})_{SNAKE}_$")

# the domain a declaration keyword must use
KEYWORD_DOMAIN = {"const": "jsCONST", "let": "jsVAR", "var": "jsVAR",
                  "function": "jsFUNC", "class": "jsCLASS"}

# member definitions
OBJ_LITERAL_RE = re.compile(r"\b(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:Object\.freeze\(\s*)?\{")
CLASS_BODY_RE = re.compile(r"\bclass\s+[A-Za-z_$][\w$]*\s*\{")
MEMBER_NAME_RE = re.compile(r"#?([A-Za-z_$][\w$]*)")
MEMBER_ACCESS_RE = re.compile(rf"(_js(?:{'|'.join(JS_DOMAINS)})_{SNAKE}_)\s*\.\s*([A-Za-z_$][\w$]*)")
THIS_ASSIGN_RE = re.compile(r"\bthis\.([A-Za-z_$][\w$]*)\s*=(?!=)")
MODIFIERS = {"async", "get", "set", "static", "constructor", "if", "for", "while", "switch", "catch"}
DATA_MARKER = "/* data */"
VENDOR_DECL = re.compile(r"VENDOR CLASSES[^\n]*?:(.*?)-->", re.I | re.S)
VENDOR_FILES_DECL = re.compile(r"VENDOR FILES[^\n]*?:(.*?)-->", re.I | re.S)
MANIFEST_NAME = "VENDORS.md"
JS_CHECKER = "lint_js.cjs"
SKIP_PARTS = {"node_modules", ".git", "dist", "build", ".venv", "venv"}
SKIP_PATHS = {"tests/fixtures", "tests\\fixtures"}
MODULE_SCRIPT = re.compile(r"<script[^>]*\btype\s*=\s*[\"']module[\"']", re.I)
ATTR_BLOCK = re.compile(r"\[[^\]]*\]")
VAR_USE = re.compile(rf"var\(\s*--(_cssVAR_{SNAKE}_)\s*\)")
EXTERNAL_REF = re.compile(r"""\b(?:src|href)\s*=\s*["'](https?:(?://)?[^"']+)["']""", re.I)
TAG_RE = re.compile(r"<(script|link)\b[^>]*>", re.I)
IMPORT_RE = re.compile(r"""@import\s+(?:url\(\s*)?["']?([^"')\s;]+)""")
STORE_KEY = re.compile(rf"^_store_[a-z0-9-]+_[a-z0-9-]+_$")
CSS_VAR_DECL = re.compile(rf"--(_cssVAR_{SNAKE}_)\s*:")

MAX_TOKENS_PER_CLASS = 4
MAX_LINES = 2000
NAMESPACE = "_jsVAR_app_"

STYLE_BLOCK = re.compile(r"<style[^>]*>(.*?)</style>", re.S | re.I)
SCRIPT_BLOCK = re.compile(r"<script(?![^>]*\b(?:src|application/json))[^>]*>(.*?)</script>", re.S | re.I)
SCRIPT_SRC = re.compile(r"<script[^>]*\bsrc\s*=\s*[\"']([^\"']+)[\"']", re.I)
SCRIPT_TAG = re.compile(r"<script\b([^>]*)>(.*?)</script>", re.S | re.I)
LINK_HREF = re.compile(r"<link[^>]*\bhref\s*=\s*[\"']([^\"']+)[\"']", re.I)
ATTR_RE = re.compile(r"""\b(class|id)\s*=\s*(["'])(.*?)\2""", re.S | re.I)
STYLE_ATTR_RE = re.compile(r"""\bstyle\s*=\s*(["'])""", re.I)
HANDLER_RE = re.compile(r"""\son[a-z]+\s*=\s*(["'])""", re.I)
SELECTOR_RE = re.compile(r"[.#]([A-Za-z_][A-Za-z0-9_-]*)")
SELECTOR_HEAD_RE = re.compile(r"[^{}]*\{")
CANDIDATE = re.compile(r"_[A-Za-z0-9_-]+_")
LEADING_COMMENT = re.compile(r"\A\s*(?:/\*.*?\*/|(?:[ \t]*//[^\n]*\n)+|<!--.*?-->)", re.S)

DECL_RE = re.compile(r"\b(const|let|var)\s+([A-Za-z_$][\w$]*)\s*=")
FUNC_RE = re.compile(r"\bfunction\s*\*?\s*([A-Za-z_$][\w$]*)\s*\(")
CLASS_RE = re.compile(r"\bclass\s+([A-Za-z_$][\w$]*)\b")
DESTRUCT_RE = re.compile(r"\b(?:const|let|var)\s*[\[{]")


class Report:
    def __init__(self, path: Path):
        self.path = path
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def err(self, msg: str):
        if msg not in self.errors:
            self.errors.append(msg)

    def warn(self, msg: str):
        if msg not in self.warnings:
            self.warnings.append(msg)


# ── helpers ───────────────────────────────────────────────────────────────

def strip_js(src: str) -> str:
    """Blank out comments and string literals, preserving offsets and newlines.

    Regex literals are not handled; a quote inside a regex can confuse the
    scanner, so project code avoids literal quotes inside regexes.
    """
    out: list[str] = []
    i, n = 0, len(src)
    while i < n:
        c = src[i]
        if c in "\"'`":
            quote = c
            out.append(" ")
            i += 1
            while i < n:
                if src[i] == "\\":
                    out.append("  ")
                    i += 2
                    continue
                if src[i] == quote:
                    out.append(" ")
                    i += 1
                    break
                out.append("\n" if src[i] == "\n" else " ")
                i += 1
            continue
        if src.startswith("//", i):
            while i < n and src[i] != "\n":
                out.append(" ")
                i += 1
            continue
        if src.startswith("/*", i):
            end = src.find("*/", i + 2)
            end = n if end == -1 else end
            out.append("".join("\n" if ch == "\n" else " " for ch in src[i:end]))
            i = end + 2 if end < n else n
            continue
        out.append(c)
        i += 1
    return "".join(out)


def depths(text: str) -> list[int]:
    result: list[int] = []
    level = 0
    for ch in text:
        if ch == "}":
            level = max(0, level - 1)
        result.append(level)
        if ch == "{":
            level += 1
    return result


def strip_css(src: str) -> str:
    """Blank out CSS comments so selectors are not read out of prose."""
    out: list[str] = []
    i, n = 0, len(src)
    while i < n:
        if src.startswith("/*", i):
            end = src.find("*/", i + 2)
            end = n if end == -1 else end
            out.append("".join("\n" if ch == "\n" else " " for ch in src[i:end]))
            i = end + 2 if end < n else n
            continue
        out.append(src[i])
        i += 1
    return "".join(out)


def matching_brace(code: str, open_pos: int) -> int:
    level = 0
    for i in range(open_pos, len(code)):
        if code[i] == "{":
            level += 1
        elif code[i] == "}":
            level -= 1
            if level == 0:
                return i
    return -1


def literal_members(code: str, open_pos: int, depth_map: list[int]) -> list[tuple[str, str]]:
    """Top-level members of an object literal or class body.

    Returns (name, kind) where kind is "method", "field" or "property".
    Shorthand `{ a }` entries and modifiers (async/get/set/static) are handled;
    the caller decides whether the name is acceptable.
    """
    body_depth = depth_map[open_pos] + 1
    end = matching_brace(code, open_pos)
    if end == -1:
        return []
    members: list[tuple[str, str]] = []
    expect_key = True
    i = open_pos + 1
    while i < end:
        if expect_key and depth_map[i] == body_depth:
            match = MEMBER_NAME_RE.match(code, i)
            if match and (i == open_pos + 1 or code[i - 1] in "{,;\n \t"):
                name = match.group(1)
                after = match.end()
                while after < end and code[after] in " \t\n":
                    after += 1
                nxt = code[after] if after < end else ""
                if name in MODIFIERS and nxt not in ":=":
                    i = after          # modifier: keep expecting the real key
                    continue
                if nxt == ":":
                    members.append((name, "property"))
                elif nxt == "(":
                    members.append((name, "method"))
                elif nxt == "=":
                    members.append((name, "field"))
                expect_key = False
                i = after
                continue
        if code[i] == "," and depth_map[i] == body_depth:
            expect_key = True          # next object-literal entry
        elif code[i] == ";" and depth_map[i] == body_depth:
            expect_key = True          # next class field
        elif code[i] == "}" and depth_map[i] == body_depth:
            expect_key = True          # end of a class method body
        i += 1
    return members


def script_order_and_inline(html: str) -> tuple[list[str], list[tuple[str, str]]]:
    """Every <script> in document order; inline blocks keep their position."""
    order: list[str] = []
    inline: list[tuple[str, str]] = []
    for match in SCRIPT_TAG.finditer(html):
        attrs, body = match.group(1), match.group(2)
        if "application/json" in attrs.lower():
            continue
        src = re.search(r"""\bsrc\s*=\s*["']([^"']+)["']""", attrs, re.I)
        if src:
            order.append(norm(src.group(1)))
        else:
            name = f"index.html <script #{len(inline) + 1}>"
            inline.append((name, body))
            order.append(name)
    return order, inline


def vendor_paths(html: str) -> list[str]:
    """Paths declared as third-party: `<!-- VENDOR FILES: vendor/, fonts/x.woff2 -->`."""
    match = VENDOR_FILES_DECL.search(html)
    if not match:
        return []
    raw = re.sub(r"\([^)]*\)", "", match.group(1))
    paths = []
    for part in raw.split(","):
        entry = norm(part.strip().strip(";"))
        if entry:
            paths.append(entry.rstrip("/"))
    return paths


def is_vendor_path(rel: str, declared: list[str]) -> bool:
    return any(rel == path or rel.startswith(path + "/") for path in declared)


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 16), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_manifest(path: Path) -> dict[str, str]:
    """Parse the VENDORS.md table into {file: sha256}."""
    text = path.read_text(encoding="utf-8")
    rows: dict[str, str] = {}
    for line in text.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 2 or set(cells[0]) <= set("-: "):
            continue
        digest = next((cell for cell in cells if re.fullmatch(r"[0-9a-fA-F]{64}", cell)), None)
        target = cells[0].strip("`")
        if digest and target and target.lower() != "file":
            rows[norm(target)] = digest.lower()
    return rows


def vendor_classes(html: str) -> list[tuple[str, str]]:
    """Classes declared as third-party: ("exact", name) or ("prefix", stem)."""
    match = VENDOR_DECL.search(html)
    if not match:
        return []
    raw = re.sub(r"\([^)]*\)", "", match.group(1))
    found: list[tuple[str, str]] = []
    for part in raw.split(","):
        entry = part.strip().strip(";")
        if not entry:
            continue
        if entry.endswith("*"):
            found.append(("prefix", entry[:-1]))
        else:
            found.append(("exact", entry))
    return found


def is_vendor(word: str, vendors: list[tuple[str, str]]) -> bool:
    return any((kind == "exact" and word == name) or (kind == "prefix" and word.startswith(name))
               for kind, name in vendors)


def header_of(text: str) -> str:
    match = LEADING_COMMENT.match(text)
    return match.group(0) if match else ""


def norm(rel: str) -> str:
    rel = rel.strip().lstrip("./").lstrip("/")
    return rel.replace("\\", "/")


# ── per-project checks ────────────────────────────────────────────────────

def run_js_checker(folder: Path, js_sources, markup_tokens, declared_vars, vendors,
                   strict_js: bool) -> dict:
    """Hand every script to the AST checker. Never silently passes."""
    payload = {
        "files": [{"name": name, "code": text, "inline": " <script " in name}
                  for name, text in js_sources],
        "markupTokens": sorted(markup_tokens),
        "markupIds": sorted(t for t in markup_tokens if t.startswith("_cssID_")),
        "declaredCssVars": sorted(declared_vars),
        "vendorClasses": [{"kind": kind, "name": name} for kind, name in vendors],
        "namespace": NAMESPACE,
        "strictJs": strict_js,
    }
    checker = Path(__file__).resolve().parent / JS_CHECKER
    if not checker.exists():
        return {"errors": [f"tooling: {checker.name} is missing — scripts were not checked"], "warnings": []}
    try:
        finished = subprocess.run(
            ["node", str(checker)],
            input=json.dumps(payload), capture_output=True, text=True, timeout=120)
    except FileNotFoundError:
        return {"errors": ["tooling: node is not installed — scripts were not checked; "
                           "install Node 18+ and re-run"], "warnings": []}
    except subprocess.TimeoutExpired:
        return {"errors": ["tooling: the JS checker timed out"], "warnings": []}
    try:
        result = json.loads(finished.stdout or "{}")
    except json.JSONDecodeError:
        detail = (finished.stderr or finished.stdout or "").strip().splitlines()
        hint = detail[-1] if detail else "no output"
        return {"errors": [f"tooling: the JS checker failed ({hint})"], "warnings": []}
    return result


def check_project(folder: Path, strict_js: bool) -> Report:
    report = Report(folder)
    index = folder / "index.html"
    html = index.read_text(encoding="utf-8")

    # ── §2 layout: exactly one HTML entry point, unlimited companions ──────
    html_files = []
    companions: list[Path] = []
    for path in sorted(folder.rglob("*")):
        if ".." in path.parts or not path.is_file():
            continue
        # a nested folder with its own index.html is a project of its own
        owners = [p for p in path.parents if p != folder.parent and (p / "index.html").exists()
                  and p != folder]
        if owners:
            continue
        if path.suffix.lower() in (".html", ".htm"):
            html_files.append(path)
        else:
            companions.append(path)

    if len(html_files) > 1:
        extra = ", ".join(str(p.relative_to(folder)) for p in html_files if p.name != "index.html")
        report.err(f"layout: a project folder holds exactly one HTML file (index.html); also found {extra}")

    # ── §2 reachability: every companion is loaded by index.html ───────────
    raw_refs = set(SCRIPT_SRC.findall(html)) | set(LINK_HREF.findall(html))
    local_refs = {r for r in raw_refs
                  if not re.match(r"^(?:https?:)?//|^data:|^mailto:|^#", r)}
    refs = {norm(r) for r in local_refs}
    css_sources: list[tuple[str, str]] = []
    js_sources: list[tuple[str, str]] = []

    declared_vendor = vendor_paths(html)
    vendor_files: list[tuple[str, Path]] = []
    for path in companions:
        rel = norm(str(path.relative_to(folder)))
        if is_vendor_path(rel, declared_vendor):
            vendor_files.append((rel, path))
            continue
        if path.suffix.lower() in (".css", ".js"):
            if rel not in refs:
                report.err(f"reachability: {rel} is not loaded by index.html (orphan file)")
            text = path.read_text(encoding="utf-8")
            target = css_sources if path.suffix.lower() == ".css" else js_sources
            target.append((rel, text))
        # other companions (images, data) are unconstrained by this convention

    # ── §9.2 vendored third-party artifacts ──────────────────────────────
    if declared_vendor:
        vendor_refs = set(refs)
        for _rel, path in vendor_files:
            if path.suffix.lower() in (".css", ".js"):
                text = path.read_text(encoding="utf-8", errors="replace")
                vendor_refs |= {norm(ref).split("/")[-1] for ref in
                                re.findall(r"""url\(\s*["']?([^"')\s]+)""", text)}
                vendor_refs |= {norm(ref) for ref in
                                re.findall(r"""@import\s+(?:url\()?["']?([^"')\s;]+)""", text)}
        for rel, path in vendor_files:
            if path.suffix.lower() in (".css", ".js") and rel not in vendor_refs:
                report.err(f"vendor: {rel} is vendored but never loaded — remove it or link it "
                           f"from index.html")

        manifest_rows: dict[str, str] = {}
        for declared in declared_vendor:
            base = folder / declared
            manifest = base / MANIFEST_NAME if base.is_dir() else (folder / declared).parent / MANIFEST_NAME
            if not manifest.exists():
                report.err(f"vendor: {declared} has no {MANIFEST_NAME} — a vendored artifact needs "
                           f"its source, version and sha256 on record")
                continue
            manifest_rows |= read_manifest(manifest)
            known = {rel for rel, _ in vendor_files}
            for rel, digest in manifest_rows.items():
                candidate = folder / rel
                if not candidate.exists():
                    report.err(f"vendor: {MANIFEST_NAME} lists {rel}, which is not in the project")
                    continue
                if rel not in known and not is_vendor_path(rel, declared_vendor):
                    report.warn(f"vendor: {MANIFEST_NAME} lists {rel}, which sits outside the "
                                f"declared vendor path")
                    continue
                actual = sha256_of(candidate)
                if actual != digest:
                    report.err(f"vendor: {rel} does not match its {MANIFEST_NAME} sha256 — a "
                               f"vendored file is shipped exactly as published, never edited")
            for rel, _path in vendor_files:
                if rel.endswith(".md"):
                    continue
                if rel not in manifest_rows:
                    report.err(f"vendor: {rel} is missing from {MANIFEST_NAME}")

    for ref in sorted(refs):
        if not ref:
            continue
        plain = re.split(r"[?#]", ref)[0]          # cache-busting queries and anchors
        if plain and not (folder / plain).exists():
            report.err(f"reachability: index.html references {ref!r}, which does not exist")

    for i, block in enumerate(STYLE_BLOCK.findall(html)):
        css_sources.append((f"index.html <style #{i + 1}>", block))
    script_order, inline_scripts = script_order_and_inline(html)
    js_sources.extend(inline_scripts)

    # ── §2 no build step, no network ──────────────────────────────────────
    vendors = vendor_classes(html)
    for ref in EXTERNAL_REF.findall(html):
        if ref.lower().startswith("http://"):
            report.err(f"network: {ref} loads over plain http — CDN assets must use https")
        if re.search(r"@latest|/latest/", ref):
            report.warn(f"network: {ref} is unpinned — a floating version changes the page "
                        f"without a commit")
    for tag in TAG_RE.finditer(html):
        markup = tag.group(0)
        if re.search(r"""rel\s*=\s*["'](?:preconnect|dns-prefetch)["']""", markup, re.I):
            continue          # a hint, not a fetched asset: SRI cannot apply
        if re.search(r"""\b(?:src|href)\s*=\s*["']https://""", markup, re.I) and "integrity=" not in markup.lower():
            report.warn(f"network: external {tag.group(1)} has no integrity attribute — "
                        f"pin the version and add SRI where the CDN publishes it")
    for name, text in css_sources:
        for target in IMPORT_RE.findall(text):
            if not re.match(r"^(https?:)?//", target):
                report.err(f"network: {name} @imports the local file {target!r} — link it from "
                           f"index.html instead (CDN @import is allowed)")
    for path in companions:
        rel = norm(str(path.relative_to(folder)))
        if is_vendor_path(rel, vendor_paths(html)):
            continue          # vendored artifacts ship as published, minified or not
        if re.search(r"\.min\.(js|css)$", path.name, re.I) or path.suffix.lower() == ".map":
            report.err(f"build: {rel} looks generated — files you author stay hand-written")

    if MODULE_SCRIPT.search(html):
        report.err("skeleton: <script type=\"module\"> is banned — every file is a classic "
                   "script ordered by index.html (§6.2)")

    # ── §7 markup hygiene ─────────────────────────────────────────────────
    if STYLE_ATTR_RE.search(html):
        report.err("html: inline style= attribute found — use a state token or a custom property")
    if HANDLER_RE.search(html):
        report.err("html: inline on*= handler found — use addEventListener in a script file")

    # ── §4 tokens in class / id attributes ────────────────────────────────
    html_tokens: set[str] = set()
    for attr, _quote, value in ATTR_RE.findall(html):
        words = value.split()
        if attr.lower() == "class":
            owned = [w for w in words if not is_vendor(w, vendors)]
            if len(owned) > MAX_TOKENS_PER_CLASS:
                report.err(f"tokens: {len(owned)} classes of your own on one element "
                           f"(max {MAX_TOKENS_PER_CLASS})")
            for word in owned:
                if not CSS_TOKEN.match(word):
                    report.err(f"class={value!r}: {word!r} is not a token "
                               f"(expected _cssCLASS_snake_name_, or declare it a vendor class)")
                html_tokens.add(word)
        else:
            if len(words) != 1:
                report.err(f"id={value!r} must be exactly one _cssID_ token")
            for word in words:
                if not CSS_TOKEN.match(word):
                    report.err(f"id={value!r}: {word!r} is not a token "
                               f"(expected _cssID_snake_name_)")
                html_tokens.add(word)

    # ── §5 CSS, across every source ───────────────────────────────────────
    var_decls: dict[str, list[str]] = {}
    for name, text in css_sources:
        header = header_of(text)
        inline = " <style " in name          # a block inside index.html, not a file
        for match in CSS_VAR_DECL.finditer(text):
            token = match.group(1).lstrip("-")   # canonical key: _cssVAR_name_
            var_decls.setdefault(token, []).append(name)
            if not inline and token not in header:
                report.err(f"header: {name} declares {token} but does not list it in its FILE INDEX")
        clean = strip_css(text)
        clean = re.sub(r"@import[^;]*;", " ", clean)
        clean = re.sub(r"url\([^)]*\)", " ", clean)
        clean = ATTR_BLOCK.sub(" ", clean)          # [href$=".css"] is not a class selector
        for head in SELECTOR_HEAD_RE.findall(clean):
            for selector_token in SELECTOR_RE.findall(head):
                if is_vendor(selector_token, vendors):
                    continue
                if not CSS_TOKEN.match(selector_token):
                    if JS_TOKEN.match(selector_token):
                        report.err(f"css: {name} uses {selector_token!r} as a selector — that is a JS name")
                    else:
                        report.err(f"css: selector {selector_token!r} in {name} is not a token")
                    continue
                body = selector_token[1:-1]
                if not 2 <= len(body.split("_", 1)[1]) <= 32:
                    report.err(f"css: {selector_token!r} in {name} — a name is 2–32 characters")
        for token in CANDIDATE.findall(clean):
            if ANY_TOKEN.match(token) or STORE_KEY.match(token):
                continue
            if token.startswith(("_css", "_js")):
                report.err(f"css: malformed token {token!r} in {name} — check the domain spelling; "
                               f"names are snake_case with no doubled underscores")
        if "!important" in text:
            report.warn(f"css: !important in {name} — only allowed in a documented @layer utilities block")
    for token, owners in var_decls.items():
        if len(owners) > 1:
            report.err(f"css: {token} is declared in {len(owners)} files ({', '.join(sorted(set(owners)))}) "
                       f"— a custom property has exactly one home")

    declared_vars = {token.lstrip("-") for token in var_decls}
    for name, text in css_sources:
        for match in VAR_USE.finditer(strip_css(text)):
            used = match.group(1)
            if used not in declared_vars:
                report.err(f"css: {name} uses var(--{used}), which no stylesheet declares — "
                           f"declare it in :root")
        header = header_of(text)
        for match in ([] if inline else re.findall(rf"--(_cssVAR_{SNAKE}_)", header)):
            if match not in var_decls:
                report.warn(f"header: {name} lists --{match}, which it does not declare here")

    # ── §6 JS: semantics are checked by the AST checker (lint_js.cjs) ─────
    js_report = run_js_checker(folder, js_sources, html_tokens, declared_vars, vendors, strict_js)
    for message in js_report.get("errors", []):
        report.err(message)
    for message in js_report.get("warnings", []):
        report.warn(message)

    order = script_order
    for owner in js_report.get("namespaceFiles", []):
        if order and owner in order and order[0] != owner:
            report.err(f"js: {owner} declares {NAMESPACE} and must be the first script loaded "
                       f"(found {order[0]!r} first)")

    # ── dead styling tokens ───────────────────────────────────────────────
    all_css = "\n".join(text for _, text in css_sources)
    all_js = "\n".join(text for _, text in js_sources)
    for token in sorted(html_tokens):
        if re.match(r"^_css(CLASS|ID)_", token) and token not in all_css and token not in all_js:
            report.warn(f"tokens: {token!r} is in the markup but no file references it")

    # ── §3 size guidance ──────────────────────────────────────────────────
    for name, text in css_sources + js_sources:
        count = text.count("\n") + 1
        if count > MAX_LINES:
            report.warn(f"size: {name} is {count} lines — consider splitting it into another file")

    return report


def is_project(folder: Path) -> bool:
    return folder.is_dir() and (folder / "index.html").exists()


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    strict_js = "--strict-js" in sys.argv[1:]
    root = Path(args[0] if args else ".").resolve()
    if not root.exists():
        print(f"error: {root} does not exist")
        return 1

    def skipped(path: Path) -> bool:
        if any(part in SKIP_PARTS for part in path.parts):
            return True
        rel = norm(str(path.relative_to(root))) if root in path.parents or path == root else ""
        return any(rel.startswith(prefix) for prefix in SKIP_PATHS)

    if is_project(root) and not skipped(root):
        projects = [root] + sorted(p for p in root.rglob("*") if is_project(p) and not skipped(p))
    else:
        projects = sorted(p for p in root.rglob("*") if is_project(p) and not skipped(p))
    if not projects:
        print(f"error: no index.html found under {root} — nothing was checked, so this is not a pass")
        return 1

    failures = 0
    for project in projects:
        report = check_project(project, strict_js)
        rel = project.relative_to(root) or Path(".")
        if report.errors:
            failures += 1
            print(f"FAIL {rel}/")
            for message in report.errors:
                print(f"  ✗ {message}")
        else:
            print(f"PASS {rel}/")
        for message in report.warnings:
            print(f"  ! {message}")

    print()
    print(f"{len(projects)} project(s) checked, {failures} failing")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
