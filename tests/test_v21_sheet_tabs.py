"""Strategy-tab finishing: creative links, takeaways, and template leftovers."""
import sys
from pathlib import Path

from openpyxl import Workbook

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import v21_sheet_tabs as tabs  # noqa: E402
from v21_rules import OPTIONS, PARAMS, sample_confidence  # noqa: E402

MATRIX = {
    "version": 1, "brand": "Brand", "product": "Product",
    "creatives": [
        {"id": "C0-12", "brand": "Brand", "format": "Image",
         "url": "https://example.com/a"},
        {"id": "C1-1", "brand": "Rival", "format": "Video",
         "url": "https://example.com/b"},
        {"id": "C2-1", "brand": "Rival Two", "format": "Image",
         "url": "https://example.com/c"},
    ],
    "parameters": [],
}
for pid, p in PARAMS.items():
    choices = [o["option"] for o in OPTIONS.get(pid, [])]
    default = choices[0] if choices else "Free text"
    MATRIX["parameters"].append({
        "gate": p["gate"], "id": pid, "name": p["name"], "type": p["type"],
        "pick": p["pick"], "labels": {c["id"]: default for c in MATRIX["creatives"]},
    })


def test_template_counts_and_mix_readline_follow_matrix():
    wb = Workbook()
    rm = wb.active
    rm.title = "Read me"
    rm["B12"] = "The 12 ads, each with a link to the original ad."
    rm["B13"] = "The coded labels: 69 parameters × 12 ads."
    cr = wb.create_sheet("Creatives")
    cr["A2"] = 'The 12 ads in this analysis. Click "Open ad" to see each original.'
    cd = wb.create_sheet("Concept diversity")
    cd["B19"] = "Unique choices across each brand's 3 ads →"
    mx = wb.create_sheet("Brand vs sales mix")
    mx["A17"] = "Read: no ad in the 12 has a brand-building job, and only one is feeling-led. x"
    assert tabs.fix_template_counts(wb, MATRIX) >= 4
    assert rm["B12"].value == "The 3 ads, each with a link to the original ad."
    assert "× 3 ads" in rm["B13"].value
    assert "The 3 ads" in cr["A2"].value
    assert "each brand's ads" in cd["B19"].value
    assert "3 of 3 ads" in mx["A17"].value and "feeling-led" in mx["A17"].value


def test_scores_na_guard_covers_all_na_variants():
    wb = Workbook()
    ws = wb.active
    ws.title = "Scores"
    ws["F41"] = '=IF(OR(Matrix!F41="",Matrix!F41="Not visible",Matrix!F41="n/a (image)"),"",1)'
    assert tabs.fix_scores_na(wb) == 1
    assert 'LEFT(Matrix!F41,3)="n/a"' in ws["F41"].value
    assert '="n/a (image)"' not in ws["F41"].value


def test_framework_focal_count_follows_matrix():
    wb = Workbook()
    ws = wb.active
    ws.title = "Framework"
    ws["A32"] = "Brand ads (3)"
    assert tabs.fix_framework_count(wb, MATRIX) == 1
    assert ws["A32"].value == "Brand ads (1)"


def test_sample_confidence_has_two_levels():
    assert sample_confidence(3, 2) == "Directional"
    assert sample_confidence(12, 9) == "Established"
    assert sample_confidence(8, 2) == "Directional"   # too few rivals


def test_every_strategy_tab_gets_three_takeaways():
    lines = tabs._takeaways(MATRIX)
    assert set(lines) == set(tabs.TAKEAWAY_SHEETS)
    for sheet, three in lines.items():
        assert len(three) == 3, sheet
        assert all(isinstance(x, str) and x.strip() for x in three), sheet
        assert all("None" not in x for x in three), sheet


def test_creative_codes_are_linked(tmp_path):
    wb = Workbook()
    ws = wb.active
    ws.title = "Persuasion levers"
    ws["C5"] = "C0-12"
    ws["D5"] = "C0-13"          # not in this run
    linked = tabs.link_creatives(wb, MATRIX)
    assert linked == 1
    assert ws["C5"].hyperlink.target == "https://example.com/a"
    assert ws["D5"].hyperlink is None


def test_template_notes_are_cleared_but_headers_kept(tmp_path):
    wb = Workbook()
    ws = wb.active
    ws.title = "Landscape"
    ws["J5"] = "Fit with mask"                     # header: renamed, not blanked
    ws["M33"] = "Category default (10 of 12)."     # note: cleared
    ws["M34"] = "Untapped as an opener; masks have a change to show."
    ws["B25"] = "how each of the 12 ads was coded"
    tabs.neutralise_template_notes(wb, MATRIX)
    assert ws["J5"].value == "Fit with need"
    assert ws["M33"].value is None
    assert ws["M34"].value is None
    assert ws["B25"].value == "how each of the 3 ads was coded"


def test_unused_ad_columns_are_hidden():
    wb = Workbook()
    ws = wb.active
    ws.title = "Fogg - why no action"
    ws["C5"] = "C0-12"
    ws["D5"] = "C0-13"
    hidden = tabs.hide_unused_creatives(wb, MATRIX)
    assert hidden == 1
    assert ws.column_dimensions["D"].hidden
    assert not ws.column_dimensions["C"].hidden


def test_long_insight_cell_with_a_creative_code_is_linked():
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "All insights"
    ws["B23"] = "C0-12: a Conversion ad with a long explanatory sentence beyond forty characters"
    tabs.link_creatives(wb, MATRIX)
    assert ws["B23"].hyperlink is not None
    assert ws["B23"].hyperlink.target == "https://example.com/a"


def test_dynamic_concept_diversity_is_not_overwritten_by_template_repair():
    wb = Workbook()
    ws = wb.active
    ws.title = "Concept diversity"
    ws["B20"] = "Dynamic builder's own value"
    matrix = {**MATRIX, "creatives": [
        {"id": f"C0-{i}", "brand": "Brand"} for i in range(1, 14)]}
    result = tabs.fix_concept_diversity(wb, matrix)
    assert result["dynamic"] is True
    assert result["creatives"] == 13
    assert ws["B20"].value == "Dynamic builder's own value"


def test_dynamic_takeaways_do_not_write_into_a_merged_title():
    wb = Workbook()
    ws = wb.active
    ws.title = "Brand vs sales mix"
    ws.merge_cells("A1:I1")  # the dynamic title reaches past fixed-column H
    ws["A1"] = "Brand vs sales mix"
    tabs.write_takeaways(wb, MATRIX)
    assert ws["K1"].value == "Key takeaways"
    assert all(ws.cell(row, 11).value for row in (2, 3, 4))
