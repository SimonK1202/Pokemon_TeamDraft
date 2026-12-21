"""Defensive coverage (R12).

The calculation tests are written first and marked strict xfail: they fail with NotImplementedError today.
Once the calculation is written they pass, strict xfail turns that into a failure, and the marker must be removed.
"""

import pytest

from teamdraft.calculators.defensive_coverage import (
    TypeTally,
    defensive_profile,
    team_defense,
)
from teamdraft.domain.mechanics import TypeChart
from teamdraft.domain.species import Species

# A small excerpt of the Gen 1 chart, enough for x0, x1/4, x1/2, x2 and x4.
CHART = TypeChart(
    types=("normal", "fire", "water", "grass", "flying", "ghost", "rock"),
    factors={
        ("fire", "fire"): 0.5,
        ("water", "fire"): 2.0,
        ("grass", "fire"): 0.5,
        ("grass", "flying"): 0.5,
        ("rock", "fire"): 2.0,
        ("rock", "flying"): 2.0,
        ("ghost", "normal"): 0.0,
    },
)
CHARIZARD = Species(6, "charizard", "Charizard", ("fire", "flying"), {})
SNORLAX = Species(143, "snorlax", "Snorlax", ("normal",), {})

not_implemented = pytest.mark.xfail(raises=NotImplementedError, strict=True, reason="structure only")


@not_implemented
def test_profile_has_every_attacking_type_of_the_generation():
    assert set(defensive_profile(SNORLAX, CHART).multipliers) == set(CHART.types)


@not_implemented
def test_single_type_uses_the_chart_factor():
    profile = defensive_profile(SNORLAX, CHART)
    assert profile.multipliers["ghost"] == 0.0
    assert profile.multipliers["water"] == 1.0


@not_implemented
def test_dual_type_multiplies_both_factors():
    profile = defensive_profile(CHARIZARD, CHART)
    assert profile.multipliers["rock"] == 4.0
    assert profile.multipliers["water"] == 2.0
    assert profile.multipliers["fire"] == 0.5
    assert profile.multipliers["grass"] == 0.25


@not_implemented
def test_team_tally_counts_weak_resistant_and_immune_members():
    team = team_defense([defensive_profile(CHARIZARD, CHART), defensive_profile(SNORLAX, CHART)], CHART)
    assert team.tally["rock"] == TypeTally(weak=1)
    assert team.tally["grass"] == TypeTally(resistant=1)
    assert team.tally["ghost"] == TypeTally(immune=1)
    assert team.tally["normal"] == TypeTally()


@not_implemented
def test_empty_team_has_a_zero_tally_for_every_type():
    team = team_defense([], CHART)
    assert team.members == ()
    assert team.tally == {type_: TypeTally() for type_ in CHART.types}
