"""
The markup this package ships works when it is copied, in both themes and
both reading directions.

Every check below is named after a defect found in the shipped components on
2026-12-10 by rendering them in headless Chrome. The accessibility lint in
``test_the_shipped_markup.py`` passed on all of them; these are the faults it
does not look for, written as static checks so they run on a runner with no
browser:

* the dialog buttons sat outside ``<form method="dialog">`` and did nothing;
* the theme toggle imported ``./theme.js``, which never shipped, and its
  module died on line one;
* the switch knob carried ``peer-checked:`` without being a sibling of the
  peer, so it never moved;
* classes named tokens the starter config does not define
  (``separator-dark``, ``surface-quaternary``, ``animate-in``): no-ops;
* white on brand blue is 3.52:1 and the secondary label 3.3:1, under 4.5:1;
* six sizes and four weights where the house rule is three and two;
* the IBAN field offered a number pad for a value that starts with letters,
  and its ``maxlength`` ignored the spaces the formatter adds;
* ``ml-``, ``left-``, ``text-left`` and friends point the wrong way in
  right-to-left pages;
* an unguarded ``localStorage`` stops the whole module where storage is
  refused;
* the starter asked the server for a ``/favicon.svg`` nobody ships.

Each guard was sabotaged once against the old markup and failed.

Author
------
`Warith HARCHAOUI, Ph.D. <https://www.linkedin.com/in/warith-harchaoui/>`_
"""

from __future__ import annotations

import filecmp
import re
from html.parser import HTMLParser
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SHIPPED = ROOT / "sprezzature_ui" / "skill" / "assets"
MARKUP = sorted(SHIPPED.rglob("*.html"))
SVGS = sorted(SHIPPED.rglob("*.svg"))
STARTER = SHIPPED / "starter-page.html"


# ── A small tree, enough to ask about parents and siblings ────────────────


class _Node:
    def __init__(self, tag: str, attrs: dict[str, str], parent: _Node | None, line: int) -> None:
        self.tag, self.attrs, self.parent, self.line = tag, attrs, parent, line
        self.children: list[_Node] = []
        self.text = ""

    @property
    def classes(self) -> list[str]:
        return self.attrs.get("class", "").split()

    def ancestors(self):
        node = self.parent
        while node is not None:
            yield node
            node = node.parent

    def walk(self):
        yield self
        for child in self.children:
            yield from child.walk()


_VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source",
         "track", "wbr", "path", "circle", "rect", "line", "polyline", "polygon", "stop", "use"}


class _Tree(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = _Node("#root", {}, None, 0)
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        node = _Node(tag, {k: v or "" for k, v in attrs}, self.stack[-1], self.getpos()[0])
        self.stack[-1].children.append(node)
        if tag not in _VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        node = _Node(tag, {k: v or "" for k, v in attrs}, self.stack[-1], self.getpos()[0])
        self.stack[-1].children.append(node)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        self.stack[-1].text += data


def _tree(path: Path) -> _Node:
    parser = _Tree()
    parser.feed(path.read_text(encoding="utf-8"))
    return parser.root


def _ids(paths: list[Path]) -> list[str]:
    return [str(p.relative_to(SHIPPED)) for p in paths]


# ── The two copies ────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("mirror", "shipped"),
    [
        (ROOT / "assets" / "components", SHIPPED / "components"),
        (ROOT / "assets" / "snippets", SHIPPED / "snippets"),
        (ROOT / "assets" / "fonts", SHIPPED / "fonts"),
        (ROOT / "references", ROOT / "sprezzature_ui" / "skill" / "references"),
    ],
    ids=["components", "snippets", "fonts", "references"],
)
def test_the_repository_copy_is_the_shipped_copy(mirror: Path, shipped: Path) -> None:
    """``assets/`` and ``references/`` are what a reader of the repository opens;
    ``sprezzature_ui/skill/`` is what ``pip install`` ships. Nothing kept them
    equal, so an edit to one copy was invisible from the other."""
    differing: list[str] = []

    def compare(cmp: filecmp.dircmp, prefix: str = "") -> None:
        differing.extend(prefix + n for n in cmp.left_only + cmp.right_only + cmp.diff_files)
        for name, sub in cmp.subdirs.items():
            compare(sub, f"{prefix}{name}/")

    compare(filecmp.dircmp(mirror, shipped, ignore=[".DS_Store", "__pycache__"]))
    # dircmp's diff_files is a shallow stat compare; confirm byte for byte.
    for path in shipped.rglob("*"):
        twin = mirror / path.relative_to(shipped)
        if path.is_file() and twin.is_file() and path.read_bytes() != twin.read_bytes():
            differing.append(str(path.relative_to(shipped)))
    assert not sorted(set(differing)), f"{mirror} and {shipped} differ: {sorted(set(differing))}"


def test_the_starter_page_copy_is_the_shipped_copy() -> None:
    assert (ROOT / "assets" / "starter-page.html").read_bytes() == STARTER.read_bytes()


# ── Behaviour ──────────────────────────────────────────────────────────────


@pytest.mark.parametrize("page", MARKUP, ids=_ids(MARKUP))
def test_a_button_in_a_dialog_can_close_it(page: Path) -> None:
    """A ``value=`` button closes its dialog only inside ``<form method="dialog">``."""
    for node in _tree(page).walk():
        if node.tag != "button" or "value" not in node.attrs:
            continue
        if not any(a.tag == "dialog" for a in node.ancestors()):
            continue
        assert any(
            a.tag == "form" and a.attrs.get("method", "").lower() == "dialog"
            for a in node.ancestors()
        ), f"{page.name}:{node.line} a dialog button outside <form method=\"dialog\"> does nothing"


@pytest.mark.parametrize("page", MARKUP, ids=_ids(MARKUP))
def test_a_module_imports_only_what_ships(page: Path) -> None:
    """A relative import a copied component cannot satisfy kills its module."""
    text = page.read_text(encoding="utf-8")
    for spec in re.findall(r"""\bimport\b[^'"]*?from\s*['"](\.{1,2}/[^'"]+)['"]""", text):
        assert (page.parent / spec).resolve().is_file(), (
            f"{page.name} imports {spec}, which this package does not ship"
        )


_PEER = re.compile(r"(?:^|:)peer-[a-z-]+:")


@pytest.mark.parametrize("page", MARKUP, ids=_ids(MARKUP))
def test_a_peer_variant_sits_on_a_sibling_of_its_peer(page: Path) -> None:
    """``peer-checked:`` compiles to ``.peer:checked ~ .x``: siblings only."""
    for node in _tree(page).walk():
        if not any(_PEER.search(c) for c in node.classes):
            continue
        siblings = node.parent.children if node.parent else []
        earlier = siblings[: siblings.index(node)]
        assert any("peer" in s.classes for s in earlier), (
            f"{page.name}:{node.line} <{node.tag}> uses a peer-* variant with no "
            f"earlier sibling marked `peer`: the rule never matches"
        )


@pytest.mark.parametrize("page", MARKUP, ids=_ids(MARKUP))
def test_storage_is_reached_only_inside_a_try(page: Path) -> None:
    """``localStorage`` throws where storage is refused; unguarded, the module stops."""
    for script in re.findall(r"<script[^>]*>(.*?)</script>", page.read_text(encoding="utf-8"), re.S):
        for line in script.splitlines():
            code = line.split("//")[0]
            if "localStorage." in code:
                assert "try" in code, f"{page.name}: unguarded storage access: {line.strip()}"


def test_the_starter_asks_only_for_files_it_ships() -> None:
    """Every local ``href``/``src`` in the starter resolves beside it, or is inline."""
    for node in _tree(STARTER).walk():
        for attr in ("href", "src"):
            ref = node.attrs.get(attr, "")
            if node.tag not in ("link", "script", "img") or not ref:
                continue
            if ref.startswith(("http://", "https://", "data:", "#")):
                continue
            assert not ref.startswith("/"), f"starter asks the server for {ref}, which nothing ships"
            assert (STARTER.parent / ref).resolve().is_file(), f"starter links {ref}, absent"


# ── Tokens ─────────────────────────────────────────────────────────────────


def _config_colors() -> dict[str, str]:
    """Every colour utility suffix the starter config defines, mapped to its value.

    Reads the ``colors: {...}`` literal by walking keys and braces; that is all
    the config's shape requires, and it keeps the test free of a JS runtime.
    The config left the starter's inline script for ``tailwind.config.js``
    when the starter moved to a compiled sheet.
    """
    text = (SHIPPED / "tailwind.config.js").read_text(encoding="utf-8")
    start = text.index("colors: {") + len("colors: ")
    depth, i = 0, start
    while True:
        depth += {"{": 1, "}": -1}.get(text[i], 0)
        i += 1
        if depth == 0:
            break
    body = text[start:i]
    out: dict[str, str] = {}
    path: list[str] = []
    for m in re.finditer(r"""(['"]?[\w-]+['"]?)\s*:\s*(\{|'[^']*'|"[^"]*")|(\})""", body):
        if m.group(3):
            if path:
                path.pop()
            continue
        key = m.group(1).strip("'\"")
        if m.group(2) == "{":
            path.append(key)
            continue
        name = "-".join([*path, *([] if key == "DEFAULT" else [key])])
        out[name] = m.group(2).strip("'\"")
    return out


COLORS = _config_colors()
_COLOR_UTILITY = re.compile(
    r"^(?:[\w\[\]&>:-]*:)?-?(?:bg|text|border(?:-[trblxyse])?|ring|ring-offset|divide|fill|stroke|"
    r"accent|placeholder|from|to|outline)-((?:brand|label|surface|separator)(?:-[\w-]+)?)(?:/\d+)?$"
)
_ANIMATIONS = {"none", "spin", "ping", "pulse", "bounce", "fade-in"}


@pytest.mark.parametrize("page", MARKUP, ids=_ids(MARKUP))
def test_every_token_class_is_one_the_starter_defines(page: Path) -> None:
    """An undefined token compiles to nothing, silently."""
    unknown: set[str] = set()
    for node in _tree(page).walk():
        for cls in node.classes:
            match = _COLOR_UTILITY.match(cls)
            if match and match.group(1) not in COLORS:
                unknown.add(cls)
            anim = re.match(r"^(?:[\w-]+:)*animate-([\w-]+)$", cls)
            if anim and anim.group(1) not in _ANIMATIONS:
                unknown.add(cls)
            if re.match(r"^(?:[\w-]+:)*(?:fade|zoom|slide)-(?:in|out)", cls):
                unknown.add(cls)
    assert not unknown, f"{page.name}: classes naming no token: {sorted(unknown)}"


def _rgb(value: str, over: tuple[float, float, float] = (255, 255, 255)) -> tuple[float, ...]:
    if value.startswith("#"):
        return tuple(int(value[i : i + 2], 16) for i in (1, 3, 5))
    r, g, b, a = (float(x) for x in re.findall(r"[\d.]+", value))
    return tuple(c * a + o * (1 - a) for c, o in zip((r, g, b), over))


def _contrast(fg: tuple[float, ...], bg: tuple[float, ...]) -> float:
    def lum(c: tuple[float, ...]) -> float:
        lin = [(v / 255) / 12.92 if v / 255 <= 0.04045 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in c]
        return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]

    hi, lo = sorted((lum(fg), lum(bg)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def _text_bearing(node: _Node) -> bool:
    return bool(node.text.strip()) and "sr-only" not in node.classes and node.tag not in (
        "script", "style", "title", "desc", "svg"
    )


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("page", MARKUP, ids=_ids(MARKUP))
def test_text_reaches_4_5_to_1_on_what_it_sits_on(page: Path, theme: str) -> None:
    """Text colour against the nearest declared background, both themes.

    Opaque fills from the config, alpha labels composited over that fill. A
    background with an opacity modifier (``bg-x/15``) is a tint over the page
    and is read as the page, which is the side a tint makes worse.
    """
    prefix = "" if theme == "light" else "dark:"
    page_bg = COLORS["surface-primary" if theme == "light" else "surface-primary-dark"]
    failures: list[str] = []

    def pick(node: _Node, kind: str, variant: str) -> str | None:
        for cls in node.classes:
            if not cls.startswith(variant) or ":" in cls[len(variant):]:
                continue
            bare = cls[len(variant):]
            if bare.startswith(kind + "-") and "/" not in bare:
                name = bare[len(kind) + 1 :]
                if name == "white":
                    return "#FFFFFF"
                if name in COLORS:
                    return COLORS[name]
        return None

    def colour(node: _Node, kind: str) -> str | None:
        # In dark mode the dark: peer wins; without one, the light class holds.
        return (pick(node, kind, prefix) if prefix else None) or pick(node, kind, "")

    for node in _tree(page).walk():
        if not _text_bearing(node):
            continue
        fg = next((c for n in [node, *node.ancestors()] if (c := colour(n, "text"))), None)
        if fg is None:
            continue
        bg = next((c for n in [node, *node.ancestors()] if (c := colour(n, "bg"))), page_bg)
        bg_rgb = _rgb(bg)
        ratio = _contrast(_rgb(fg, bg_rgb), bg_rgb)
        if ratio < 4.5:
            failures.append(f"{page.name}:{node.line} {node.text.strip()[:30]!r} {fg} on {bg}: {ratio:.2f}")
    assert not failures, "\n".join(failures)


# ── Type ───────────────────────────────────────────────────────────────────

_SIZE = re.compile(r"^(?:[\w-]+:)*text-(\[\d+px\]|xs|sm|base|lg|xl|[2-9]xl)$")
_WEIGHT = re.compile(r"^(?:[\w-]+:)*font-(thin|extralight|light|normal|medium|semibold|bold|extrabold|black)$")


def test_the_markup_uses_two_weights_and_three_sizes() -> None:
    """Roboto at 400 and 700, three sizes, no spaced capitals: the house rule.

    Fourteen sizes made a page noisy; hierarchy comes from weight and space.
    """
    sizes: set[str] = set()
    for page in MARKUP:
        for node in _tree(page).walk():
            for cls in node.classes:
                if m := _SIZE.match(cls):
                    sizes.add(m.group(1))
                if m := _WEIGHT.match(cls):
                    assert m.group(1) in ("normal", "bold"), f"{page.name}:{node.line} font-{m.group(1)}"
                assert not re.match(r"^(?:[\w-]+:)*(uppercase|tracking-wide|tracking-wider|tracking-widest)$", cls), (
                    f"{page.name}:{node.line} {cls}: no spaced capitals"
                )
    assert len(sizes) <= 3, f"sizes in use: {sorted(sizes)}"


@pytest.mark.parametrize("svg", SVGS, ids=_ids(SVGS))
def test_a_chart_uses_two_weights(svg: Path) -> None:
    weights = set(re.findall(r'font-weight="([^"]+)"', svg.read_text(encoding="utf-8")))
    assert weights <= {"400", "700", "normal", "bold"}, f"{svg.name}: {weights}"


# ── Forms ──────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("page", MARKUP, ids=_ids(MARKUP))
def test_a_formatted_field_admits_its_own_example(page: Path) -> None:
    """The placeholder is a value the field must accept, separators included."""
    for node in _tree(page).walk():
        if node.tag != "input" or not (example := node.attrs.get("placeholder")):
            continue
        if "maxlength" in node.attrs:
            assert int(node.attrs["maxlength"]) >= len(example), (
                f"{page.name}:{node.line} maxlength {node.attrs['maxlength']} < {len(example)}, "
                f"the length of its own example {example!r}"
            )
        if re.search(r"[A-Za-z]", example):
            assert node.attrs.get("inputmode") not in ("numeric", "decimal", "tel"), (
                f"{page.name}:{node.line} a number pad for an example with letters: {example!r}"
            )


# ── Direction ──────────────────────────────────────────────────────────────

_PHYSICAL = re.compile(
    r"^(?:[\w-]+:)*-?(?:m[lr]|p[lr]|left|right|border-[lr]|rounded-[lr]|rounded-[tb][lr]|scroll-m[lr])-"
    r"|^(?:[\w-]+:)*(?:text-left|text-right|float-left|float-right|border-[lr])$"
)


@pytest.mark.parametrize("page", MARKUP, ids=_ids(MARKUP))
def test_a_direction_is_logical_not_physical(page: Path) -> None:
    """``ms-``/``start-``/``text-start`` follow ``dir``; ``ml-``/``left-`` do not."""
    physical = sorted(
        {f"{node.line}:{cls}" for node in _tree(page).walk() for cls in node.classes if _PHYSICAL.match(cls)}
    )
    assert not physical, f"{page.name}: physical direction classes {physical}"


# ── Speed: what a slow phone pays for the starter head ─────────────────────
#
# Measured on deraison.ai on 2026-12-30 (1.6 Mbit/s, 150 ms RTT, cold cache):
# the Tailwind Play CDN plus Google Fonts held first paint at about 7 s; a
# compiled sheet and self-hosted WOFF2 brought it under half a second. A
# compiled sheet placed where the CDN script was then lost specificity ties
# to the page's own <style>, because the CDN injects its rules at the END of
# <head>. Preloading the body font was tried and delayed first paint.

STARTER_CSS = SHIPPED / "starter-page.css"
STARTER_CONFIG = SHIPPED / "tailwind.config.js"


def _head(path: Path) -> list[_Node]:
    """The elements of ``<head>``, in document order."""
    head = next(n for n in _tree(path).walk() if n.tag == "head")
    return list(head.walk())[1:]


def test_the_starter_compiles_nothing_in_the_browser() -> None:
    """No Play CDN, no Google Fonts: both hold first paint on a slow phone."""
    text = STARTER.read_text(encoding="utf-8")
    for host in ("cdn.tailwindcss.com", "fonts.googleapis.com", "fonts.gstatic.com"):
        assert host not in text, f"starter loads {host}"


def test_the_compiled_sheet_comes_last_in_the_head() -> None:
    """After every <style>, so it wins the ties the CDN used to win."""
    head = _head(STARTER)
    sheets = [n for n in head if n.tag == "link" and n.attrs.get("rel") == "stylesheet"]
    assert sheets and sheets[-1].attrs["href"] == "./starter-page.css"
    assert head.index(sheets[-1]) > max(i for i, n in enumerate(head) if n.tag == "style")


def test_the_starter_preloads_no_font() -> None:
    """A font preload competes with the CSS that blocks rendering; text swaps anyway."""
    preloads = [n for n in _head(STARTER) if n.tag == "link" and n.attrs.get("rel") == "preload"
                and n.attrs.get("as") == "font"]
    assert not preloads, f"font preloads at lines {[n.line for n in preloads]}"


@pytest.mark.parametrize("sheet", sorted(SHIPPED.rglob("*.css")), ids=_ids(sorted(SHIPPED.rglob("*.css"))))
def test_every_font_face_swaps(sheet: Path) -> None:
    """``block`` is the default: up to three seconds of invisible text."""
    for block in re.findall(r"@font-face\s*\{[^}]*\}", sheet.read_text(encoding="utf-8")):
        assert re.search(r"font-display\s*:\s*swap", block), f"{sheet.name}: {block[:80]}"


def _selector(cls: str) -> str:
    """The class as Tailwind writes it in a selector, escapes included."""
    return "." + re.sub(r"([^A-Za-z0-9_-])", r"\\\1", cls)


def test_the_compiled_sheet_holds_every_class_the_starter_uses() -> None:
    """A class added to the page and not rebuilt into the sheet styles nothing."""
    css = STARTER_CSS.read_text(encoding="utf-8")
    used = {cls for node in _tree(STARTER).walk() for cls in node.classes}
    missing = sorted(cls for cls in used if _selector(cls) not in css)
    assert not missing, f"rebuild starter-page.css (see tailwind.config.js): {missing}"


@pytest.mark.parametrize("name", ["starter-page.css", "tailwind.config.js"])
def test_the_build_files_copy_is_the_shipped_copy(name: str) -> None:
    assert (ROOT / "assets" / name).read_bytes() == (SHIPPED / name).read_bytes()
