"""Adapter tests. All records below are SYNTHETIC; no network is used."""

import csv
import json

import pytest
from conftest import CHALLENGE_FILE, REPO_ROOT

from artist_hand.datasets.lock import ChallengeRegistry, Purpose, select_records
from artist_hand.datasets.manifest import (
    AttributionStatus,
    DatasetManifest,
    DimensionBasis,
    StudyRole,
)
from artist_hand.ingestion import nga, pilot, rijksmuseum
from artist_hand.ingestion.candidates import classify_attribution
from artist_hand.ingestion.http import Fetcher, FetchError

ACCEPTED = frozenset({"Synthetic Painter"})


@pytest.mark.parametrize(
    "statement, expected",
    [
        ("Synthetic Painter", AttributionStatus.ACCEPTED),
        ("  Synthetic   Painter ", AttributionStatus.ACCEPTED),
        ("attributed to Synthetic Painter", AttributionStatus.ATTRIBUTED),
        ("Studio of Synthetic Painter", AttributionStatus.STUDIO),
        ("Rembrandt Workshop (Possibly Synthetic Painter)", AttributionStatus.STUDIO),
        ("Follower of Synthetic Painter", AttributionStatus.FOLLOWER),
        ("copy after Synthetic Painter", AttributionStatus.COPY),
        ("Circle of Synthetic Painter", AttributionStatus.CIRCLE),
        ("Synthetic Painter, Another Hand", AttributionStatus.UNKNOWN),
        ("Synthetic Painter (mentioned on object)", AttributionStatus.UNKNOWN),
        ("Synthetic Painter (II)", AttributionStatus.UNKNOWN),
    ],
)
def test_classify_attribution(statement, expected):
    assert classify_attribution(statement, ACCEPTED) is expected


def test_fetcher_refuses_hosts_outside_allow_list():
    fetcher = Fetcher(frozenset({"example.org"}))
    with pytest.raises(FetchError, match="allow-list"):
        fetcher.get("https://elsewhere.example/x")
    with pytest.raises(FetchError, match="allow-list"):
        fetcher.get("http://example.org/x")


RULE = {"candidates_px_per_mm": [2, 4, 8], "server_oversampling": 1.5, "minimum_retained_fraction": 0.9}


def test_working_scale_is_largest_that_keeps_enough_paintings():
    assert pilot.choose_working_scale([6.0] * 9 + [3.0], RULE) == 4.0
    assert pilot.choose_working_scale([12.0] * 10, RULE) == 8.0
    assert pilot.choose_working_scale([6.0] * 8 + [3.0] * 2, RULE) == 2.0


def test_working_scale_fails_loudly_when_nothing_qualifies():
    with pytest.raises(ValueError):
        pilot.choose_working_scale([1.0], RULE)
    with pytest.raises(ValueError):
        pilot.choose_working_scale([], RULE)


def test_forbidden_works_cannot_enter_the_pilot_corpus():
    registry = ChallengeRegistry.from_json(CHALLENGE_FILE)
    config = {"forbidden_substrings": ["Vermeer"]}
    ok = {"artwork_id": "a", "artist_as_catalogued": "Synthetic Painter", "accession_id": "SYN-1"}
    pilot.check_forbidden([ok], config, registry)
    for bad in (
        {**ok, "artist_as_catalogued": "Studio of Johannes Vermeer"},
        {**ok, "accession_id": "sk-a-1595"},
    ):
        with pytest.raises(pilot.ForbiddenWorkError):
            pilot.check_forbidden([bad], config, registry)


def _write(path, header, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=header)
        writer.writeheader()
        writer.writerows(rows)


def test_nga_adapter_on_synthetic_tables(tmp_path):
    objects = ["objectid", "accessionnum", "title", "beginyear", "endyear", "medium",
               "attribution", "creditline", "classification"]
    base = dict(title="SYNTHETIC", beginyear="1660", endyear="1665", medium="oil on canvas",
                creditline="SYNTHETIC", classification="Painting")
    _write(tmp_path / "objects.csv", objects, [
        dict(base, objectid="1", accessionnum="S.1", attribution="Synthetic Painter"),
        dict(base, objectid="2", accessionnum="S.2", attribution="Studio of Synthetic Painter"),
        dict(base, objectid="3", accessionnum="S.3", attribution="Synthetic Painter",
             classification="Drawing"),
        dict(base, objectid="4", accessionnum="S.4", attribution="Somebody Else"),
        dict(base, objectid="5", accessionnum="S.5", attribution="Synthetic Painter"),
    ])
    dims = ["objectid", "element", "dimensiontype", "dimension", "unitname"]
    _write(tmp_path / "objects_dimensions.csv", dims, [
        dict(objectid="1", element="framed", dimensiontype="height", dimension="90", unitname="centimeters"),
        dict(objectid="1", element="framed", dimensiontype="width", dimension="80", unitname="centimeters"),
        dict(objectid="1", element="overall", dimensiontype="height", dimension="50", unitname="centimeters"),
        dict(objectid="1", element="overall", dimensiontype="width", dimension="40", unitname="centimeters"),
        dict(objectid="5", element="framed", dimensiontype="height", dimension="90", unitname="centimeters"),
        dict(objectid="5", element="framed", dimensiontype="width", dimension="80", unitname="centimeters"),
    ])
    images = ["iiifurl", "viewtype", "sequence", "width", "height", "openaccess", "depictstmsobjectid"]
    _write(tmp_path / "published_images.csv", images, [
        dict(iiifurl="https://api.nga.gov/iiif/syn-1", viewtype="primary", sequence="0",
             width="4000", height="5000", openaccess="1", depictstmsobjectid="1"),
        dict(iiifurl="https://api.nga.gov/iiif/syn-5", viewtype="primary", sequence="0",
             width="4000", height="5000", openaccess="0", depictstmsobjectid="5"),
    ])
    spec = {"syn": {"match": ["Synthetic Painter"], "accepted": ["Synthetic Painter"]}}
    found = {c.accession_id: c for c in nga.candidates(
        tmp_path, spec, retrieved_on="2026-01-01", source_record="synthetic")}
    assert set(found) == {"S.1", "S.2", "S.5"}
    one = found["S.1"]
    assert (one.height_mm, one.width_mm, one.dimension_basis) == (500.0, 400.0, DimensionBasis.SUPPORT)
    assert one.native_pixels_per_mm() == pytest.approx(10.0)
    assert one.exclusion_reason() is None
    assert "studio" in found["S.2"].exclusion_reason()
    assert found["S.5"].iiif_base is None
    assert found["S.5"].exclusion_reason() == "no openly available image"


def _linked_art(statement="Synthetic Painter", part="drager", rights=True):
    en = [{"id": rijksmuseum.AAT_ENGLISH}]
    carrier = {
        "access_point": [{"id": "https://iiif.micr.io/SYNTH/full/max/0/default.jpg"}],
        "referred_to_by": (
            [{"_label": "Public Domain", "content": "https://creativecommons.org/publicdomain/mark/1.0/"}]
            if rights else []
        ),
    }

    def dim(axis, value):
        return {"classified_as": [{"id": "x", "equivalent": [{"id": axis}]}],
                "identified_by": [{"content": part}],
                "unit": {"id": rijksmuseum.AAT_CM}, "value": value}

    return {
        "id": "https://id.rijksmuseum.nl/SYNTHETIC",
        "identified_by": [
            {"type": "Identifier", "classified_as": [{"id": rijksmuseum.AAT_ACCESSION}], "content": "SYN-A-1"},
            {"type": "Name", "language": en, "content": "SYNTHETIC title"},
        ],
        "produced_by": {
            "referred_to_by": [{"language": en, "content": statement}],
            "timespan": {"begin_of_the_begin": "1660-01-01T00:00:00Z", "end_of_the_end": "1662-12-31T23:59:59Z"},
        },
        "dimension": [dim(rijksmuseum.AAT_HEIGHT, "50"), dim(rijksmuseum.AAT_WIDTH, "40.5")],
        "subject_of": [{"digitally_carried_by": [carrier]}],
        "made_of": [{"notation": [{"@language": "en", "@value": "canvas"}]},
                    {"notation": [{"@language": "en", "@value": "oil paint (paint)"}]}],
    }


def test_rijksmuseum_record_is_parsed():
    c = rijksmuseum.parse_object(_linked_art(), "syn", ACCEPTED, "2026-01-01")
    assert c.artwork_id == "rijks-SYN-A-1"
    assert c.attribution_status is AttributionStatus.ACCEPTED
    assert (c.height_mm, c.width_mm, c.dimension_basis) == (500.0, 405.0, DimensionBasis.SUPPORT)
    assert (c.date_earliest, c.date_latest) == (1660, 1662)
    assert c.iiif_base == "https://iiif.micr.io/SYNTH"
    assert c.licence_url == "https://creativecommons.org/publicdomain/mark/1.0/"
    assert (c.support, c.medium) == ("canvas", "oil paint (paint)")


def test_rijksmuseum_frame_dimensions_are_ignored():
    c = rijksmuseum.parse_object(_linked_art(part="lijst"), "syn", ACCEPTED, "2026-01-01")
    assert c.height_mm is None and c.dimension_basis is DimensionBasis.UNKNOWN
    assert c.exclusion_reason() == "no documented dimensions"


def test_rijksmuseum_missing_rights_excludes_the_work():
    c = rijksmuseum.parse_object(_linked_art(rights=False), "syn", ACCEPTED, "2026-01-01")
    assert c.exclusion_reason() == "no rights statement for the image"


def test_rijksmuseum_qualified_attribution_is_not_accepted():
    c = rijksmuseum.parse_object(
        _linked_art("attributed to Synthetic Painter"), "syn", ACCEPTED, "2026-01-01")
    assert c.attribution_status is AttributionStatus.ATTRIBUTED


def test_committed_pilot_manifest_is_valid_and_clean():
    """The one test that reads real (committed) data: structure only, no claims."""
    path = REPO_ROOT / "datasets" / "pilot-v1" / "manifest.json"
    manifest = DatasetManifest.model_validate(json.loads(path.read_text(encoding="utf-8")))
    registry = ChallengeRegistry.from_json(CHALLENGE_FILE)
    usable = select_records(manifest, Purpose.TRAINING, registry)
    assert usable and all(r.role is StudyRole.REFERENCE for r in usable)
    for record in manifest.records:
        assert "vermeer" not in record.artist_as_catalogued.lower()
        assert record.role is not StudyRole.CHALLENGE
    for record in usable:
        (image,) = record.images
        assert record.attribution_status is AttributionStatus.ACCEPTED
        assert image.rights_statement and image.licence_url
        assert record.image_pixels_per_mm(image) >= 4.0


def _met(prefix="", public=True, measurements=None):
    return {
        "objectID": 1, "accessionNumber": "SYN.1", "isPublicDomain": public,
        "primaryImage": "https://images.metmuseum.org/SYNTHETIC.jpg",
        "classification": "Paintings", "title": "SYNTHETIC",
        "artistPrefix": prefix, "artistDisplayName": "Synthetic Painter", "artistSuffix": "",
        "objectBeginDate": 1660, "objectEndDate": 1665, "medium": "Oil on canvas",
        "measurements": measurements if measurements is not None else [
            {"elementName": "Framed", "elementMeasurements": {"Height": 90.0, "Width": 80.0}},
            {"elementName": "Overall", "elementMeasurements": {"Height": 50.0, "Width": 40.0}},
        ],
        "creditLine": "SYNTHETIC", "objectURL": "https://www.metmuseum.org/art/collection/search/1",
    }


def test_met_record_is_parsed_and_frame_is_ignored():
    from artist_hand.ingestion import met

    c = met.parse_object(_met(), "syn", ACCEPTED, "2026-01-01")
    assert c.artwork_id == "met-SYN.1" and c.attribution_status is AttributionStatus.ACCEPTED
    assert (c.height_mm, c.width_mm, c.dimension_basis) == (500.0, 400.0, DimensionBasis.SUPPORT)
    assert c.iiif_base is None and c.image_url.endswith("SYNTHETIC.jpg")
    c.native_width_px, c.native_height_px = 2000, 2500
    assert c.native_pixels_per_mm() == pytest.approx(5.0) and c.exclusion_reason() is None


def test_met_prefix_and_rights_are_respected():
    from artist_hand.ingestion import met

    copy = met.parse_object(_met(prefix="Copy after"), "syn", ACCEPTED, "2026-01-01")
    assert copy.artist_as_catalogued == "Copy after Synthetic Painter"
    assert copy.attribution_status is AttributionStatus.COPY
    closed = met.parse_object(_met(public=False), "syn", ACCEPTED, "2026-01-01")
    assert closed.image_url is None and closed.exclusion_reason() == "no openly available image"
    framed_only = met.parse_object(
        _met(measurements=[{"elementName": "Framed", "elementMeasurements": {"Height": 9, "Width": 8}}]),
        "syn", ACCEPTED, "2026-01-01")
    assert framed_only.exclusion_reason() == "no documented dimensions"


def test_scale_needed_depends_on_whether_the_source_can_resize():
    entry = {"exclusion_reason": None, "native_pixels_per_mm": 5.0, "iiif_base": "https://x"}
    assert "below the 6.0" in pilot._reason(entry, 6.0, 4.0)
    assert pilot._reason({**entry, "iiif_base": None}, 6.0, 4.0) is None
    assert "below the 4.0" in pilot._reason(
        {**entry, "iiif_base": None, "native_pixels_per_mm": 3.9}, 6.0, 4.0)
    assert pilot.derivative_url({"iiif_base": None, "image_url": "https://d/x.jpg"}, 6.0) == "https://d/x.jpg"
    assert pilot.derivative_url({"iiif_base": "https://i/a", "width_mm": 100.0}, 6.0) == "https://i/a/full/600,/0/default.jpg"


def test_pilot_v2_keeps_every_v1_painting_unchanged_and_adds_a_third_institution():
    def load(version):
        path = REPO_ROOT / "datasets" / version / "manifest.json"
        return DatasetManifest.model_validate(json.loads(path.read_text(encoding="utf-8")))

    v1, v2 = load("pilot-v1"), load("pilot-v2")
    new = {r.artwork_id: r for r in v2.records}
    for record in v1.records:
        assert new[record.artwork_id] == record
    registry = ChallengeRegistry.from_json(CHALLENGE_FILE)
    usable = select_records(v2, Purpose.TRAINING, registry)
    assert len({r.institution for r in usable}) == 3
    assert not any("vermeer" in r.artist_as_catalogued.lower() for r in v2.records)
    for record in usable:
        assert record.image_pixels_per_mm(record.images[0]) >= 4.0


def _smk(production=None, part="Netto", public=True, iiif=True):
    return {
        "object_number": "SYN1", "public_domain": public, "has_image": True,
        "rights": "https://creativecommons.org/publicdomain/mark/1.0/",
        "image_iiif_id": "https://iip.smk.dk/iiif/jp2/SYNTHETIC.jp2" if iiif else None,
        "image_native": "https://api.smk.dk/api/v1/download/SYNTHETIC.jpg",
        "image_width": 4000, "image_height": 5000,
        "titles": [{"title": "SYNTHETIC"}], "techniques": ["Olie på lærred"],
        "production_date": [{"start": "1660-01-01T00:00:00.000Z", "end": "1665-12-31T00:00:00.000Z"}],
        "production": production or [{"creator": "Painter, Synthetic"}],
        "dimensions": [
            {"part": part, "type": "højde", "unit": "centimeter", "value": "50"},
            {"part": part, "type": "bredde", "unit": "millimeter", "value": "400"},
        ],
    }


SMK_ACCEPTED = frozenset({"Painter, Synthetic"})


def test_smk_item_is_parsed():
    from artist_hand.ingestion import smk

    c = smk.parse_item(_smk(), "syn", SMK_ACCEPTED, "2026-01-01")
    assert c.artwork_id == "smk-SYN1" and c.attribution_status is AttributionStatus.ACCEPTED
    assert (c.height_mm, c.width_mm, c.dimension_basis) == (500.0, 400.0, DimensionBasis.SUPPORT)
    assert c.iiif_base.endswith("SYNTHETIC.jp2") and c.image_url is None
    assert (c.date_earliest, c.date_latest) == (1660, 1665)
    assert c.native_pixels_per_mm() == pytest.approx(10.0) and c.exclusion_reason() is None
    no_iiif = smk.parse_item(_smk(iiif=False), "syn", SMK_ACCEPTED, "2026-01-01")
    assert no_iiif.iiif_base is None and no_iiif.image_url.endswith("SYNTHETIC.jpg")


@pytest.mark.parametrize(
    "production",
    [
        [{"creator": "Painter, Synthetic", "creator_role": "Kopi efter"}],
        [{"creator": "Painter, Synthetic", "notes": "Tilskrevet"}],
        [{"creator": "Painter, Synthetic"}, {"creator": "Other, Hand"}],
        [{"creator": "Other, Hand", "notes": "tidligere tilskrevet Synthetic Painter"}],
    ],
)
def test_smk_roles_notes_and_second_makers_are_never_accepted(production):
    from artist_hand.ingestion import smk

    c = smk.parse_item(_smk(production), "syn", SMK_ACCEPTED, "2026-01-01")
    assert c.attribution_status is not AttributionStatus.ACCEPTED


def test_smk_framed_size_and_closed_images_are_not_used():
    from artist_hand.ingestion import smk

    framed = smk.parse_item(_smk(part="Brutto"), "syn", SMK_ACCEPTED, "2026-01-01")
    assert framed.exclusion_reason() == "no documented dimensions"
    closed = smk.parse_item(_smk(public=False), "syn", SMK_ACCEPTED, "2026-01-01")
    assert closed.exclusion_reason() == "no openly available image"


def _cma(qualifier=None, licence="CC0", role="artist"):
    return {
        "id": 1, "accession_number": "SYN.1", "share_license_status": licence, "title": "SYNTHETIC",
        "creation_date_earliest": 1660, "creation_date_latest": 1665, "technique": "oil on canvas",
        "url": "https://clevelandart.org/art/SYN.1", "creditline": "SYNTHETIC",
        "creators": [{"description": "Synthetic Painter (Dutch, 1600–1670)", "qualifier": qualifier, "role": role}],
        "dimensions": {"framed": {"height": 0.9, "width": 0.8}, "unframed": {"height": 0.5, "width": 0.4}},
        "images": {"full": {"url": "https://openaccess-cdn.clevelandart.org/SYN.1/SYN.1_full.tif",
                            "width": "4000", "height": "5000"}},
    }


def test_cleveland_record_is_parsed_and_qualifiers_respected():
    from artist_hand.ingestion import cleveland

    c = cleveland.parse_record(_cma(), "syn", ACCEPTED, "2026-01-01")
    assert c.artwork_id == "cma-SYN.1" and c.attribution_status is AttributionStatus.ACCEPTED
    assert (c.height_mm, c.width_mm) == (500.0, 400.0) and c.image_url.endswith("_full.tif")
    assert c.native_pixels_per_mm() == pytest.approx(10.0) and c.exclusion_reason() is None
    attributed = cleveland.parse_record(_cma("attributed to"), "syn", ACCEPTED, "2026-01-01")
    assert attributed.attribution_status is AttributionStatus.ATTRIBUTED
    other_role = cleveland.parse_record(_cma(role="designer"), "syn", ACCEPTED, "2026-01-01")
    assert other_role.attribution_status is not AttributionStatus.ACCEPTED
    closed = cleveland.parse_record(_cma(licence="Copyrighted"), "syn", ACCEPTED, "2026-01-01")
    assert closed.exclusion_reason() == "no openly available image"


def test_fixed_working_scale_survives_a_survey_the_rule_cannot_satisfy():
    assert pilot.choose_working_scale([12.0] * 10, RULE) == 8.0
    with pytest.raises(ValueError):
        pilot.choose_working_scale([1.0] * 10, RULE)
