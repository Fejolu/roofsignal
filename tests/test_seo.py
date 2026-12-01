import re
from bs4 import BeautifulSoup
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def test_cloudflare_has_a_real_not_found_page():
    content = read("404.html")
    assert '<meta name="robots" content="noindex,follow">' in content
    assert content.count("<h1>") == 1


def test_homepage_targets_independent_inspection_and_a_concrete_outcome():
    content = read("index.html")
    assert "Dakinspectie met drone | RoofSignal" in content
    assert "Begin met één gebouw." in content
    assert "VvE beheerders" in content
    assert "onderhoudsprioriteiten" in content


def test_indexable_pages_have_one_h1_and_a_canonical():
    for path in ROOT.glob("*.html"):
        content = path.read_text(encoding="utf-8")
        if 'content="noindex' in content:
            continue
        assert len(re.findall(r"<h1(?:\s[^>]*)?>", content)) == 1, path.name
        assert content.count('rel="canonical"') == 1, path.name


def test_sitemap_contains_unique_public_urls_only():
    root = ET.parse(ROOT / "sitemap.xml").getroot()
    namespace = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    locations = [node.text for node in root.findall("s:url/s:loc", namespace)]
    assert len(locations) == len(set(locations))
    assert all(url.startswith("https://www.roofsignal.nl/") for url in locations)
    assert not any(re.search(r"/portal-|/404(?:$|/)", url) for url in locations)
    assert not any("/inspectie-" in url and url != "https://www.roofsignal.nl/inspectie-boeken/" for url in locations)


def test_local_seo_pages_stay_consolidated_on_work_area():
    assert not list(ROOT.glob("inspectie-*.html"))
    redirects = read("_redirects")
    assert "/inspectie-* /werkgebied 301" in redirects
    assert "/inspectie-*.html /werkgebied 301" in redirects


def test_public_footers_end_with_knowledge_base_then_backoffice():
    pages = list(ROOT.glob("*.html")) + [ROOT / "de-parken" / "index.html"]
    for path in pages:
        content = path.read_text(encoding="utf-8")
        if '<footer class="footer"' not in content:
            continue
        footer = content.split('<footer class="footer"', 1)[1].split("</footer>", 1)[0]
        knowledge = footer.find(">Kennisbank</a>")
        portal = footer.find('href="https://backoffice.roofsignal.nl">Backoffice</a>')
        assert knowledge >= 0, path.name
        assert portal > knowledge, path.name
        assert 'footer-company-spacer' in footer[0:knowledge], path.name


def test_public_navigation_uses_one_approach_and_proposal_destination():
    pages = list(ROOT.glob("*.html")) + list((ROOT / "de-parken").glob("*.html"))
    for path in pages:
        content = path.read_text(encoding="utf-8")
        assert '<a href="/werkwijze">Werkwijze</a>' not in content, path.name
        if '<nav class="nav"' in content:
            nav = content.split('<nav class="nav"', 1)[1].split("</nav>", 1)[0]
            assert ">Tarieven</a>" in nav, path.name
            assert "bouwvoortgang" not in nav, path.name
            assert "stormrespons" not in nav, path.name
            assert "Property Intelligence" not in nav, path.name
    rates = read("tarieven.html")
    assert "Aanpak &amp; offerte" in rates
    assert 'id="aanpak"' in rates
    assert "Scope &amp; voorstel" in rates


def test_public_prices_distinguish_starting_quotes_and_fixed_pilot():
    for path in ("index.html", "tarieven.html"):
        content = read(path)
        assert "Vanaf €361,79 incl. btw" in content, path
        assert "Vanaf €750 excl. btw" in content, path
        assert "offerte" in content.lower(), path
        assert "€1.000" not in content and "€1.250" not in content, path
    costs = read("kennisbank-dakinspectie-kosten.html")
    cost_text = BeautifulSoup(costs, "html.parser").main.get_text(" ", strip=True)
    assert "€361,79" in cost_text and "€664,29" in cost_text
    assert "Alle bedragen inclusief btw." in cost_text
    assert "Alle bedragen exclusief btw." in cost_text
    assert all(price in costs for price in ("€750", "€1.000", "€1.250", "€400", "€550"))
    assert '/inspectie-boeken/' in costs and '/inspectie-boeken/#vve' in costs
    pilot = read("de-parken/index.html")
    assert "€361,79 incl. btw" in pilot
    assert "Vanaf €" not in pilot
    assert "€356,95" not in pilot and "€295" not in pilot
    assert "25 bevestigde opdrachten" not in pilot


def test_diensten_dropdown_opens_from_its_menu_item():
    css = read("assets/public.css")
    nav_services = css.split(".nav-services {", 1)[1].split("}", 1)[0]
    assert "position: relative" in nav_services
    assert "position: static" not in nav_services
    dropdown = css.split(".services-dropdown {", 1)[1].split("}", 1)[0]
    assert "left: 0" in dropdown
    assert "top: 100%" in dropdown
    assert "right: auto" in dropdown
    assert "margin" not in dropdown
    assert "right: 24px" not in css
    assert ".nav-services:hover .services-dropdown" in css
    assert ".nav-services:focus-within .services-dropdown" in css
    bridge = css.split(".services-dropdown:before {", 1)[1].split("}", 1)[0]
    assert "top: -" in bridge
    assert "height:" in bridge
    pages = [
        path for path in ROOT.rglob("*.html")
        if "apps" not in path.parts and "dist" not in path.parts and "node_modules" not in path.parts
    ]
    checked = 0
    for path in pages:
        content = path.read_text(encoding="utf-8")
        if 'class="nav-services"' not in content:
            continue
        parent = BeautifulSoup(content, "html.parser").select_one(".nav-services")
        trigger = parent.select_one(":scope > .nav-services-trigger")
        dropdown = parent.select_one(":scope > .services-dropdown")
        assert trigger is not None and trigger.get_text(strip=True) == "Diensten", path
        assert dropdown is not None and dropdown.find("a") is not None, path
        checked += 1
    assert checked >= 2
