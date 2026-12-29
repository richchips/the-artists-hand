"""Census of where paintings by the reference artists are held, from Wikidata.

    python scripts/survey_wikidata.py docs/surveys/wikidata_census.csv

Metadata only: no images are requested. Wikidata is used to decide where to
look, never as a source of attribution. Statements qualified with "nature of
statement" or "sourcing circumstances" (attributed to, circle of, ...) are
left out. The "collection" property mixes present and former owners, so the
counts are an upper bound for any one institution.
"""

from __future__ import annotations

import csv
import json
import sys
import urllib.parse
import urllib.request
from collections import Counter, defaultdict

ARTISTS = {
    "Q314889": "de-hooch",
    "Q346808": "ter-borch",
    "Q355213": "metsu",
    "Q505150": "maes",
    "Q205863": "steen",
    "Q335927": "dou",
    "Q959236": "van-mieris",
    "Q217715": "netscher",
    "Q352954": "fabritius",
}
QUERY = """
SELECT ?p ?artist ?coll ?collLabel (SAMPLE(?img) AS ?image) (SAMPLE(?h) AS ?height)
       (SAMPLE(?w) AS ?width) (SAMPLE(?qual) AS ?qualified) WHERE {
  VALUES ?artist { ARTIST_IDS }
  ?p wdt:P31 wd:Q3305213 ; p:P170 ?st . ?st ps:P170 ?artist .
  OPTIONAL { ?st pq:P5102|pq:P1480 ?qual }
  OPTIONAL { ?p wdt:P195 ?coll }
  OPTIONAL { ?p wdt:P18 ?img } OPTIONAL { ?p wdt:P2048 ?h } OPTIONAL { ?p wdt:P2049 ?w }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
} GROUP BY ?p ?artist ?coll ?collLabel
""".replace("ARTIST_IDS", " ".join(f"wd:{qid}" for qid in ARTISTS))
HEADERS = {
    "User-Agent": "the-artists-hand/0.1.0.dev0 (+https://github.com/richchips/the-artists-hand)",
    "Accept": "application/sparql-results+json",
}


def main(out_path: str) -> None:
    url = "https://query.wikidata.org/sparql?" + urllib.parse.urlencode({"query": QUERY})
    with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=120) as r:
        rows = json.load(r)["results"]["bindings"]
    table: dict[str, Counter] = defaultdict(Counter)
    complete: Counter = Counter()
    for row in rows:
        if "qualified" in row:
            continue
        collection = row.get("collLabel", {}).get("value", "(no collection stated)")
        table[collection][ARTISTS[row["artist"]["value"].rsplit("/", 1)[1]]] += 1
        if all(key in row for key in ("image", "height", "width")):
            complete[collection] += 1
    keys = sorted(ARTISTS.values())
    with open(out_path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["collection", "paintings", "with_image_and_dimensions", *keys])
        for name in sorted(table, key=lambda c: (-sum(table[c].values()), c)):
            counts = table[name]
            per_artist = [counts[k] for k in keys]
            writer.writerow([name, sum(counts.values()), complete[name], *per_artist])
    print(f"{len(rows)} statements, {len(table)} collections -> {out_path}")


if __name__ == "__main__":
    main(sys.argv[1])
