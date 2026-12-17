import re
from bs4 import BeautifulSoup, Tag


_BOILERPLATE_SELECTORS = (
    "script",
    "style",
    "noscript",
    "nav",
    "header",
    "footer",
    "aside",
    "form",
    "button",
    "svg",
    "[role='navigation']",
    "[role='banner']",
    ".nhsuk-breadcrumb",
    ".nhsuk-review-date",
    ".nhsuk-back-link",
    ".cdc-social",
    ".cdc-page-title-bar",
    ".sf-related-links",
    ".sf-tags",
)


def extract_medical_text(html: str, source_org: str) -> tuple[str, str]:
    """Extract clean title and section-structured body text from an official medical webpage."""
    soup = BeautifulSoup(html, "lxml")

    page_title = ""
    h1 = soup.find("h1")
    if h1:
        page_title = h1.get_text(" ", strip=True)
    elif soup.title:
        page_title = soup.title.get_text(" ", strip=True)

    container = _select_main_container(soup, source_org)
    if container is None:
        return page_title, ""

    for selector in _BOILERPLATE_SELECTORS:
        for node in container.select(selector):
            node.decompose()

    lines: list[str] = []
    for element in container.find_all(["h1", "h2", "h3", "h4", "p", "li"]):
        # Skip list items inside another already-processed element or empty tags.
        if element.name in ("p",) and element.find_parent("li") is not None:
            continue
        text = re.sub(r"\s+", " ", element.get_text(" ", strip=True)).strip()
        if not text or len(text) < 3:
            continue
        if _is_boilerplate_line(text):
            continue

        if element.name in ("h1", "h2", "h3", "h4"):
            lines.append(f"## {text}")
        elif element.name == "li":
            lines.append(f"- {text}")
        else:
            lines.append(text)

    # Deduplicate adjacent identical lines produced by nested wrappers.
    deduped: list[str] = []
    for line in lines:
        if not deduped or deduped[-1] != line:
            deduped.append(line)

    return page_title, "\n".join(deduped).strip()


def _select_main_container(soup: BeautifulSoup, source_org: str) -> Tag | None:
    if source_org == "WHO":
        return (
            soup.select_one("article.sf-detail-body-wrapper")
            or soup.select_one("article")
            or soup.select_one("main")
        )
    if source_org == "MedlinePlus":
        return (
            soup.select_one("#topic-summary")
            or soup.select_one("article")
            or soup.select_one("main")
        )
    if source_org == "NHS":
        return soup.select_one("main#maincontent") or soup.select_one("main")
    if source_org == "CDC":
        return soup.select_one("main") or soup.select_one("article")
    return soup.select_one("main") or soup.select_one("article") or soup.body


def _is_boilerplate_line(text: str) -> bool:
    lower = text.lower().strip()
    skip_phrases = (
        "page last reviewed:",
        "next review due:",
        "find out more about",
        "share this page",
        "print this page",
        "skip to main content",
        "last reviewed:",
        "مشاركة الصفحة",
    )
    return any(lower.startswith(prefix) for prefix in skip_phrases)
