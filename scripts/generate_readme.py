#!/usr/bin/env python3
"""Generate the README icon catalog from the SVG files and their previews."""

import re
from html import escape, unescape
from pathlib import Path
from urllib.parse import quote
from xml.etree import ElementTree


ROOT = Path(__file__).resolve().parent.parent
SVG_NS = "http://www.w3.org/2000/svg"
PREVIEW_SIZE = 40
ElementTree.register_namespace("", SVG_NS)
GROUPS = {
    "copilot-studio": ("Copilot Studio", "Navigation items from the Copilot Studio menu.", "preview.html"),
    "portal": ("Maker Portal", "Navigation and components from the Power Apps maker portal.", "icons.html"),
    "power-apps": ("Power Apps", "App types from the Type column in the Power Apps list.", "preview.html"),
    "ppac": ("Power Platform admin center", "Tabs from the Power Platform admin center (PPAC) navigation menu.", "preview.html"),
    "solution": ("Solutions", "Menu items and components from the solution explorer.", "solution-icons-preview.html"),
}
PORTAL = {
    "agent": ("Agents", "Open and manage AI agents."),
    "ai-hub": ("AI hub", "Explore AI capabilities and models."),
    "app": ("Apps", "Open and manage apps."),
    "business-skill": ("Business skills", "Manage business skills for agents."),
    "catalog": ("Catalog", "Find reusable components in the catalog."),
    "choice": ("Choices", "Manage choices for Dataverse columns."),
    "connection": ("Connections", "Manage connections to data sources and services."),
    "create": ("Create", "Create a new Power Platform component."),
    "custom-connector": ("Custom connectors", "Create and manage custom connectors for APIs."),
    "dataflow": ("Dataflows", "Retrieve, transform, and load data."),
    "flow": ("Flows", "Open and manage automations."),
    "home": ("Home", "Go to the maker portal home page."),
    "learn": ("Learn", "Find learning resources for makers."),
    "link-data": ("Link data", "Link data from other sources."),
    "monitor": ("Monitor", "View app diagnostics and activity."),
    "plan": ("Plans", "Create and view plans for Power Platform solutions."),
    "semantic-model": ("Semantic models", "Open and manage semantic data models."),
    "solution": ("Solution", "Bundle components and manage solutions."),
    "table": ("Tables", "Open and manage Dataverse tables."),
    "test": ("Test", "Icon for testing."),
    "website": ("Websites", "Open and manage Power Pages websites."),
    "wrap-project": ("Wrap projects", "Manage projects that package canvas apps as mobile apps."),
}
DESCRIPTIONS = {
    "copilot-studio": {
        "agents": "Create and manage AI agents.",
        "workflows": "Create and manage automated workflows.",
        "apps": "Open apps from the Apps (Preview) menu item.",
    },
    "power-apps": {
        "canvas-app": "App with a custom-designed screen layout.",
        "model-driven-app": "App with an interface based on the Dataverse data model.",
        "code-app": "App built with code and a web framework.",
    },
    "ppac": {
        "environments": "View and manage Power Platform environments.",
        "environment-groups": "Group environments and manage them together.",
        "inventory": "View an inventory of Power Platform resources.",
        "usage": "View Power Platform usage.",
        "tenant-settings": "Manage settings for the entire tenant.",
        "data-preview": "Manage data gateways from the Data (preview) tab.",
        "data-integration": "Manage data integrations.",
        "data-export": "Manage data exports.",
        "power-apps": "Open the admin page for Power Apps.",
        "power-automate": "Open the admin page for Power Automate.",
        "power-pages": "Open the admin page for Power Pages.",
        "dynamics-365-apps": "Open the admin page for Dynamics 365 apps.",
        "dynamics-365-agents": "Open the admin page for Dynamics 365 agents.",
        "copilot-studio": "Open the admin page for Copilot Studio.",
        "dynamics-365-commerce": "Open the admin page for Dynamics 365 Commerce.",
        "dataverse": "Open the admin page for Dataverse.",
    },
}
SOLUTION_ICON_TYPES = {
    "Exacte fontcontour omgezet naar SVG": "Original font outline converted to SVG",
    "Gedeeld icoon: dezelfde SVG als andere items": "SVG shared with other menu items",
    "Originele inline SVG": "Original inline SVG",
}


def preview_entries(folder, preview):
    if folder.name == "portal":
        return PORTAL

    content = (folder / preview).read_text(encoding="utf-8")
    entries = {}
    section = None
    for match in re.finditer(r"<article>(.*?)</article>|<h2>(.*?)</h2>", content, re.S):
        article, heading = match.groups()
        if article is None:
            section = unescape(heading)
            continue
        title, = re.findall(r"<h[23]>(.*?)</h[23]>", article)
        name = unescape(title)
        if folder.name == "solution":
            stem = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
            icon, kind = (unescape(text) for text in re.findall(r"<small>(.*?)</small>", article))
            description = f"{SOLUTION_ICON_TYPES[kind]} ({icon})."
            if stem == "tables-uitklappijl":
                name = "Tables — expand arrow"
                description = "Arrow used to expand the Tables menu item."
        else:
            filename, *_ = re.findall(r"<figcaption>(.*?)</figcaption>", article)
            stem = Path(filename).stem
            description = DESCRIPTIONS[folder.name][stem]
            if folder.name == "ppac":
                description = f"{section}: {description}"
        if stem in entries:
            raise ValueError(f"{preview}: duplicate menu item {stem}")
        entries[stem] = (name, description)
    return entries


def write_thumbnail(path, source):
    thumbnail = ROOT / "previews" / path.relative_to(ROOT / "icons")
    size = str(PREVIEW_SIZE)
    tile = ElementTree.Element(f"{{{SVG_NS}}}svg", {
        "width": size, "height": size,
        "viewBox": f"0 0 {size} {size}", "color": "#242424",
    })
    ElementTree.SubElement(tile, f"{{{SVG_NS}}}rect", {
        "x": "0.5", "y": "0.5", "width": str(PREVIEW_SIZE - 1), "height": str(PREVIEW_SIZE - 1),
        "rx": "6", "fill": "#ffffff", "stroke": "#cbd5e1",
    })
    icon = ElementTree.fromstring(source)
    icon.attrib.update({"x": "4", "y": "4", "width": "32", "height": "32"})
    tile.append(icon)
    thumbnail.parent.mkdir(parents=True, exist_ok=True)
    thumbnail.write_bytes(ElementTree.tostring(tile, encoding="utf-8") + b"\n")
    return thumbnail


def asset_cell(path, label):
    href = escape(quote(path.relative_to(ROOT).as_posix()))
    source = path.read_text(encoding="utf-8")
    preview = escape(quote(write_thumbnail(path, source).relative_to(ROOT).as_posix()))
    return (
        f'<td><a href="{href}"><img src="{preview}" width="{PREVIEW_SIZE}" height="{PREVIEW_SIZE}" '
        f'alt="{escape(label)} SVG"></a></td>'
    )


def generate():
    sections = []
    toc = []
    folders = {path.name for path in (ROOT / "icons").iterdir() if path.is_dir()}
    if folders != GROUPS.keys():
        raise ValueError(f"Icon folders and categories do not match: {sorted(folders ^ GROUPS.keys())}")

    for slug, (title, intro, preview) in GROUPS.items():
        folder = ROOT / "icons" / slug
        entries = preview_entries(folder, preview)
        files = {path.stem: path for path in folder.glob("*.svg")}
        regular = {stem for stem in files if not stem.endswith("-filled")}
        filled = {stem.removesuffix("-filled") for stem in files if stem.endswith("-filled")}
        if entries.keys() != regular or filled - regular:
            raise ValueError(
                f"{slug}: mismatched metadata: {sorted(entries.keys() ^ regular)}; "
                f"filled icons without a standard variant: {sorted(filled - regular)}"
            )

        anchor = re.sub(r"[^a-z0-9]+", "-", title.lower())
        toc.append(f"- [{title}](#{anchor}) · {len(entries)} icons")
        columns = "<th>Name</th><th>Description</th><th>Standard</th>"
        if filled:
            columns += "<th>Filled</th>"
        lines = [
            f"## {title}\n",
            f"{intro}\n",
            f'<table width="100%">\n<thead><tr>{columns}</tr></thead>\n<tbody>',
        ]
        for stem, (name, description) in entries.items():
            lines.append(f"<tr>\n<td><strong>{escape(name)}</strong></td>\n<td>{escape(description)}</td>")
            lines.append(asset_cell(files[stem], name))
            if filled:
                lines.append(asset_cell(files[f"{stem}-filled"], f"{name} (filled)") if stem in filled else "<td>—</td>")
            lines.append("</tr>")
        lines.append("</tbody>\n</table>")
        sections.append("\n".join(lines))

    return "\n\n".join([
        "# Power Platform Icons",
        "A catalog of Microsoft Power Platform icons, grouped by product or area. "
        "Previews use a light background for contrast in both GitHub themes. "
        "Select any preview to open the original SVG file.",
        "> A dash in the **Filled** column means that variant is not available.",
        "## Contents\n\n" + "\n".join(toc),
        *sections,
        "## Updating the catalog\n\n"
        "When adding icons, update their metadata in the original preview or "
        "[the generator script](scripts/generate_readme.py). Then regenerate the catalog and its preview images "
        "with `python3 scripts/generate_readme.py` (Python 3.9 or later).",
    ]) + "\n"


if __name__ == "__main__":
    (ROOT / "README.md").write_text(generate(), encoding="utf-8")
