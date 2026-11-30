from app.crawler.parsers.carnegie import CarnegieParser
from app.crawler.parsers.carnegie_europe import CarnegieEuropeParser


def test_cms_people_and_media_are_not_publications():
    parser = CarnegieParser("Carnegie", "https://carnegieendowment.org", {})
    for collection in ("people", "inTheMedia"):
        assert (
            parser._parse_api_doc(
                {
                    "doc": {
                        "relationTo": collection,
                        "value": {
                            "title": "Not a publication",
                            "path": {"canonicalPath": "/people/example"},
                        },
                    }
                }
            )
            is None
        )


def test_europe_listing_does_not_import_other_centers():
    parser = CarnegieEuropeParser("Europe", "https://carnegieendowment.org", {})
    entries = parser.parse_list_page("""<a href="/europe/strategic-europe/2026/11/research">A European research publication</a>
        <a href="/emissary/2026/11/other">A publication from another center</a>
        <a href="/people/researcher">An expert profile</a>""")
    assert len(entries) == 1
    assert "/europe/" in entries[0]["url"]
