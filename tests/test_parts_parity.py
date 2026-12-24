"""Automated 1:1 Bandai Manual Parts-List Parity regression test for all kits."""

from __future__ import annotations

from src.validation.parts_parity_gate import verify_all_kits


def test_all_kits_match_official_bandai_parts_list() -> None:
    results = verify_all_kits()
    assert len(results) >= 3, "Expected at least h191, h192, and wmh26 manifests"
    failures = [f"{r.kit_key}: {r.errors}" for r in results if not r.passed]
    assert not failures, "Parts-List Parity Gate failed:\n" + "\n".join(failures)
