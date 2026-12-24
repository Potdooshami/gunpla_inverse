"""Automated 1:1 Bandai Manual Parts-List Parity regression test for all kits."""

from __future__ import annotations

from src.validation.parts_parity_gate import verify_all_kits, verify_kit_web_refs


def test_all_kits_match_official_bandai_parts_list() -> None:
    results = verify_all_kits()
    assert len(results) >= 3, "Expected at least h191, h192, and wmh26 manifests"
    failures = [f"{r.kit_key}: {r.errors}" for r in results if not r.passed]
    assert not failures, "Parts-List Parity Gate failed:\n" + "\n".join(failures)


def test_all_kits_have_3way_runner_compare_assets() -> None:
    results = verify_all_kits()
    ref_failures = []
    for r in results:
        grade, kit_id = r.kit_key.split("/")
        errs = verify_kit_web_refs(grade, kit_id)
        if errs:
            ref_failures.extend(errs)
    assert not ref_failures, "3-Way Runner Compare Gate failed:\n" + "\n".join(ref_failures)
