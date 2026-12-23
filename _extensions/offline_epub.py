"""Keep the EPUB package independent of the website layout and navigation aliases."""

import re
from html import unescape
from urllib.parse import unquote

from docutils import nodes
from sphinx.builders.epub3 import Epub3Builder
from sphinx.util import docname_join


_RENAMED_SECTIONS = {
    ("tutorials/inputs/inputevent", "actions"): "input-actions",
    (
        "tutorials/export/exporting_for_web",
        "calling-javascript-from-script",
    ): "interacting-with-the-browser-and-javascript",
}


def _offline_head(app, name, template, context, doctree):
    # The EPUB theme already declares its charset and viewport. The website's
    # Open Graph descriptions can contain raw '<' from class hierarchies.
    context["metatags"] = ""
    body = context.get("body")
    if not isinstance(body, str):
        return
    # Documentation examples can include legacy HTML. Retain the example
    # while making its rendered markup valid in a reading system.
    body = body.replace("<center>", '<div style="text-align: center">').replace("</center>", "</div>")
    if name == "tutorials/platform/web/html5_shell_classref":
        # The JS domain embeds a multi-paragraph parameter description
        # inside its own paragraph. Keep all of the inner blocks.
        body = re.sub(
            r"(<li><p><strong>[^<]+</strong>[^\n]+? -- )(<p>.+?</p>)\s*</p></li>",
            r"\1</p>\2</li>",
            body,
            flags=re.DOTALL,
        )
    context["body"] = body


class OfflineEpubBuilder(Epub3Builder):
    def init(self):
        # Use Sphinx's XHTML templates instead of the website's favicon,
        # navigation and article widgets.
        self.config.templates_path = []
        self.config.epub_css_files = []
        self.config.html_static_path = []
        self.config.html_extra_path = []
        self.app.connect("html-page-context", _offline_head, priority=600)
        super().init()

    def write_doc(self, docname, doctree):
        # Some generated reference links contain the website suffix explicitly.
        # Change only links that actually resolve to another bundled document.
        for ref in doctree.findall(nodes.reference):
            uri = ref.get("refuri", "")
            path, _, fragment = uri.partition("#")
            if uri in {"res://", "http://", "https://"}:
                # A bare scheme in a class description is an example, not a URL.
                ref.replace_self(list(ref.children))
            elif path.endswith(".webp") and len(ref) == 1 and isinstance(ref[0], nodes.image):
                # Keep the embedded image without a separate navigation
                # target that would require an XHTML fallback.
                ref.replace_self(list(ref.children))
            elif path.endswith(".html"):
                target = docname_join(docname, unquote(path[:-5]))
                if target in self.env.found_docs:
                    fragment = _RENAMED_SECTIONS.get((target, fragment), fragment)
                    ref["refuri"] = path[:-5] + self.out_suffix + ("#" + fragment if fragment else "")
            elif "[url=https://" in path and ":" not in path.partition("[url=")[0]:
                # Some generated external targets include their markup prefix.
                ref["refuri"] = "https://" + uri.partition("[url=https://")[2]
        super().write_doc(docname, doctree)

    def build_toc(self):
        super().build_toc()
        # Sphinx assigns different play orders to repeated targets. EPUB 3
        # permits omitting this legacy attribute in the NCX. Keep all links.
        toc = self.outdir / "toc.ncx"
        text = toc.read_text(encoding="utf-8")
        toc.write_text(re.sub(r' playOrder="[0-9]+"', "", text), encoding="utf-8")

    def build_content(self):
        # Sphinx keys the manifest by filenames, but the TOC uses escaped
        # URIs (e.g. class_%40gdscript) and can list one page under many
        # headings. Keep only the first occurrence for the reading order.
        toc = self.refnodes
        pages = {}
        for ref in toc:
            if "#" not in ref["refuri"]:
                name = unquote(unescape(ref["refuri"]))
                pages.setdefault(name, {**ref, "refuri": name})
        self.refnodes = list(pages.values())
        try:
            super().build_content()
        finally:
            # Both navigation documents still need all encoded links.
            self.refnodes = toc


def setup(app):
    app.add_builder(OfflineEpubBuilder, override=True)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
