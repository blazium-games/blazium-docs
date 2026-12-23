"""Public addresses and discovery indexes for the HTML docs."""

from pathlib import Path
from urllib.parse import quote
from xml.etree import ElementTree


def address(app, name):
    suffix = "" if name == "index" else quote(name) + ".html"
    return app.config.html_baseurl.rstrip("/") + "/" + suffix


def page_context(app, name, template, context, doctree):
    if app.builder.name != "html" or name not in app.env.found_docs:
        return
    url = address(app, name)
    context["pageurl"] = url
    if name == "index":
        # sphinxext.opengraph builds the URL from the physical index.html filename.
        context["metatags"] = context["metatags"].replace(
            f'property="og:url" content="{url}index.html"', f'property="og:url" content="{url}"'
        )
    context["docs_schema"] = {
        "@context": "https://schema.org",
        "@type": "CollectionPage" if name == "index" else "TechArticle",
        "url": url,
        "name": app.env.titles[name].astext(),
        "inLanguage": app.config.language,
        "version": app.config.html_context["blazium_version"],
        "isPartOf": {
            "@type": "WebSite",
            "name": "Blazium Engine documentation",
            "url": address(app, "index"),
        },
    }


def publish_indexes(app, error):
    if error or app.builder.name != "html":
        return
    dest = Path(app.outdir)
    version = app.config.html_context["blazium_version"]
    base = app.config.html_context["godot_version"]
    title = f"# Blazium Engine documentation\n\nAPI reference for Blazium {version}, based on Godot {base}."
    links = [
        "index",
        "about/introduction",
        "about/system_requirements",
        "getting_started/first_2d_game/index",
        "getting_started/first_3d_game/index",
        "tutorials/editor/ai_agents",
        "classes/index",
    ]
    urls = ElementTree.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    entries = {}
    for name in sorted(app.env.found_docs):
        if not (dest / (name + ".html")).is_file():
            raise RuntimeError(f"Missing HTML for {name}")
        url = address(app, name)
        ElementTree.SubElement(ElementTree.SubElement(urls, "url"), "loc").text = url
        label = app.env.titles[name].astext().replace("[", r"\[").replace("]", r"\]")
        entries[name] = f"- [{label}]({url})"
    ElementTree.ElementTree(urls).write(dest / "sitemap.xml", encoding="utf-8", xml_declaration=True)

    intro = [title, "", "## Start here", ""]
    intro.extend(entries[name] for name in links if name in entries)
    intro.extend([
        "",
        "## More resources",
        "",
        "- [Complete page index](" + address(app, "index") + "llms-full.txt)",
        "- [Blazium Engine downloads](https://blazium.app/download)",
        "- [Blazium Games publishing and storefront guides](https://docs.blazium.games/)",
    ])
    (dest / "llms.txt").write_text("\n".join(intro) + "\n", encoding="utf-8")
    full = [title, "", "## Articles and class reference", ""]
    full.extend(entries.values())
    (dest / "llms-full.txt").write_text("\n".join(full) + "\n", encoding="utf-8")


def setup(app):
    app.connect("html-page-context", page_context, priority=650)
    app.connect("build-finished", publish_indexes)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
