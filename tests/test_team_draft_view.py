from teamdraft.calculators.defensive_coverage import DefensiveProfile, TeamDefense, TypeTally
from teamdraft.domain.game import Game, VersionGroup
from teamdraft.domain.mechanics import Ruleset, Stat, TypeChart
from teamdraft.domain.species import Species
from teamdraft.reporting.team_draft import (
    Effect,
    build_draft_view,
    effect_of,
    is_draft_supported,
    pokemon_defense_view,
    team_defense_view,
    type_badge,
)

GEN1_STATS = (Stat.HP, Stat.ATTACK, Stat.DEFENSE, Stat.SPECIAL, Stat.SPEED)
GEN2_STATS = (Stat.HP, Stat.ATTACK, Stat.DEFENSE, Stat.SPECIAL_ATTACK, Stat.SPECIAL_DEFENSE, Stat.SPEED)
YELLOW = Game(3, "yellow", "Yellow", VersionGroup(2, "yellow", 1))
CRYSTAL = Game(6, "crystal", "Crystal", VersionGroup(4, "crystal", 2))
GEN1_RULES = Ruleset(1, GEN1_STATS, TypeChart(("normal",)), damage_class_by_type=True)
GEN2_RULES = Ruleset(2, GEN2_STATS, TypeChart(("normal",)), damage_class_by_type=True)


def test_draft_is_supported_for_gen_1_only():
    assert is_draft_supported(YELLOW)
    assert not is_draft_supported(CRYSTAL)


def test_view_has_6_team_and_2_option_slots():
    view = build_draft_view(YELLOW, GEN1_RULES, level=50)
    assert [slot.label for slot in view.team_slots] == [f"Team {n}" for n in range(1, 7)]
    assert [slot.label for slot in view.option_slots] == ["Option 1", "Option 2"]


def test_each_pokemon_has_4_moves_and_2_option_moves():
    view = build_draft_view(YELLOW, GEN1_RULES, level=50)
    assert sum(not move.is_option for move in view.moves) == 4
    assert sum(move.is_option for move in view.moves) == 2


def test_stats_follow_the_generation():
    assert build_draft_view(YELLOW, GEN1_RULES, 50).stat_labels == ("HP", "Atk", "Def", "Spc", "Spe")
    assert "SpA" in build_draft_view(CRYSTAL, GEN2_RULES, 50).stat_labels


def test_details_not_in_gen_1_are_marked():
    gen1 = {d.label: d.available for d in build_draft_view(YELLOW, GEN1_RULES, 50).details}
    gen2 = {d.label: d.available for d in build_draft_view(CRYSTAL, GEN2_RULES, 50).details}
    assert gen1 == {"Nature": False, "Ability": False, "Held item": False}
    assert gen2 == {"Nature": False, "Ability": False, "Held item": True}


def test_level_and_iv_are_passed_through():
    view = build_draft_view(YELLOW, GEN1_RULES, level=42)
    assert (view.level, view.iv) == (42, 0)


def test_coverage_areas_per_move_pokemon_and_team():
    view = build_draft_view(YELLOW, GEN1_RULES, 50)
    assert view.move_coverage.label == "Offensive"
    assert [a.label for a in view.pokemon_coverage] == ["Offensive", "Defensive"]
    assert [a.label for a in view.team_coverage] == ["Offensive", "Defensive"]


# Defensive coverage. Profiles are built by hand: the view must not depend on the calculation.
CHARIZARD = Species(6, "charizard", "Charizard", ("fire", "flying"), {})
SNORLAX = Species(143, "snorlax", "Snorlax", ("normal",), {})
TYPES = ("normal", "rock", "grass", "ghost")
CHARIZARD_PROFILE = DefensiveProfile(CHARIZARD, {"normal": 1.0, "rock": 4.0, "grass": 0.25, "ghost": 1.0})
SNORLAX_PROFILE = DefensiveProfile(SNORLAX, {"normal": 1.0, "rock": 1.0, "grass": 1.0, "ghost": 0.0})


def test_pokemon_defense_without_pokemon_has_placeholder_rows_per_multiplier():
    buckets = pokemon_defense_view(None)
    assert [(b.label, b.effect) for b in buckets] == [
        ("×4", Effect.WEAK), ("×2", Effect.WEAK), ("×½", Effect.RESIST), ("×¼", Effect.RESIST), ("×0", Effect.IMMUNE)
    ]
    assert all(b.badges is None for b in buckets)


def test_pokemon_defense_groups_types_by_multiplier():
    buckets = {b.label: [badge.abbreviation for badge in b.badges] for b in pokemon_defense_view(CHARIZARD_PROFILE)}
    assert buckets == {"×4": ["ROC"], "×2": [], "×½": [], "×¼": ["GRA"], "×0": []}


def test_effect_of_each_multiplier():
    assert [effect_of(m) for m in (4, 2, 1, 0.5, 0.25, 0)] == [
        Effect.WEAK, Effect.WEAK, Effect.NEUTRAL, Effect.RESIST, Effect.RESIST, Effect.IMMUNE
    ]


def test_type_badge_has_abbreviation_name_and_color_with_fallback():
    assert type_badge("fire").abbreviation == "FIR"
    assert type_badge("fire").name == "Fire"
    assert type_badge("shadow").abbreviation == "SHA"  # not in the badge list: first 3 letters, grey


def test_team_defense_without_team_is_placeholder_for_every_type():
    table = team_defense_view(None, TYPES, ("Team 1", "Team 2"))
    assert table.header == ("Attacking type", "Team 1", "Team 2", "Weak", "Resist", "Immune")
    assert [badge.abbreviation for badge, _ in table.rows] == ["NOR", "ROC", "GRA", "GHO"]
    assert all(cell is None for _, cells in table.rows for cell in cells)


def test_team_defense_shows_members_then_tally_and_leaves_empty_slots_open():
    tally = {
        "normal": TypeTally(),
        "rock": TypeTally(weak=1),
        "grass": TypeTally(resistant=1),
        "ghost": TypeTally(immune=1),
    }
    team = TeamDefense((CHARIZARD_PROFILE, SNORLAX_PROFILE), tally)
    rows = {badge.abbreviation: cells for badge, cells in team_defense_view(team, TYPES, ("T1", "T2", "T3")).rows}
    assert rows["ROC"] == ("×4", "×1", None, "1", "0", "0")
    assert rows["GHO"] == ("×1", "×0", None, "0", "0", "1")


def test_draft_view_has_defense_placeholders_for_all_types_of_the_generation():
    view = build_draft_view(YELLOW, GEN1_RULES, 50)
    assert len(view.pokemon_defense) == 5
    assert [badge.abbreviation for badge, _ in view.team_defense.rows] == ["NOR"]  # GEN1_RULES has one type only
    assert view.team_defense.header[1:7] == tuple(f"Team {n}" for n in range(1, 7))
