"""View model for the team draft screen: which slots, stats, details, moves and coverage areas to show.

Only the layout skeleton for now (placeholders). Selection and calculators fill it later.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

from teamdraft.calculators.defensive_coverage import DefensiveProfile, TeamDefense
from teamdraft.domain.game import Game
from teamdraft.domain.mechanics import Ruleset
from teamdraft.domain.team import MAX_MOVES, MAX_TEAM_SIZE
from teamdraft.reporting.game_overview import STAT_LABELS

# Gen 1 first; a generation is added here once its draft screen is checked.
DRAFT_GENERATIONS = frozenset({1})
OPTION_SLOTS = 2  # R5: bench Pokémon, not part of team coverage
OPTION_MOVES = 2  # per Pokémon, not part of coverage (R8 says 1; widened on request)
DEFAULT_IV = 0  # R3: IVs are ignored for now

# Generation in which each build detail first exists in the games.
DETAIL_INTRODUCED = {"Nature": 3, "Ability": 3, "Held item": 2}

MULTIPLIER_LABELS = {4.0: "×4", 2.0: "×2", 1.0: "×1", 0.5: "×½", 0.25: "×¼", 0.0: "×0"}
# One row per multiplier for each Pokémon, strongest first. x1 is left out: it is the normal case and would list
# most types.
DEFENSE_BUCKETS = (4.0, 2.0, 0.5, 0.25, 0.0)
TALLY_LABELS = ("Weak", "Resist", "Immune")

# 3-letter abbreviation and badge color per type, until there are type symbols. Colors as commonly used for types.
TYPE_BADGES = {
    "normal": ("NOR", "#A8A77A"),
    "fighting": ("FIG", "#C22E28"),
    "flying": ("FLY", "#A98FF3"),
    "poison": ("POI", "#A33EA1"),
    "ground": ("GRO", "#E2BF65"),
    "rock": ("ROC", "#B6A136"),
    "bug": ("BUG", "#A6B91A"),
    "ghost": ("GHO", "#735797"),
    "steel": ("STE", "#B7B7CE"),
    "fire": ("FIR", "#EE8130"),
    "water": ("WAT", "#6390F0"),
    "grass": ("GRA", "#7AC74C"),
    "electric": ("ELE", "#F7D02C"),
    "psychic": ("PSY", "#F95587"),
    "ice": ("ICE", "#96D9D6"),
    "dragon": ("DRA", "#6F35FC"),
    "dark": ("DAR", "#705746"),
    "fairy": ("FAI", "#D685AD"),
}
UNKNOWN_TYPE_COLOR = "#888888"


@dataclass(frozen=True)
class DetailSlot:
    label: str
    available: bool  # False: the mechanic does not exist in this generation


@dataclass(frozen=True)
class PokemonSlot:
    label: str
    is_option: bool


@dataclass(frozen=True)
class MoveSlot:
    label: str
    is_option: bool


@dataclass(frozen=True)
class CoverageArea:
    label: str
    description: str


class Effect(StrEnum):
    """How an attacking type hits; the GUI picks the highlight from it."""

    WEAK = "weak"  # x2, x4
    NEUTRAL = "neutral"  # x1
    RESIST = "resist"  # x1/2, x1/4
    IMMUNE = "immune"  # x0


@dataclass(frozen=True)
class TypeBadge:
    abbreviation: str  # e.g. "FIR"
    name: str  # e.g. "Fire", for hover text
    color: str  # hex background


@dataclass(frozen=True)
class DefenseBucket:
    """One row of a Pokémon's defensive coverage: a multiplier and the attacking types that hit with it."""

    label: str  # e.g. "×2"
    effect: Effect
    badges: tuple[TypeBadge, ...] | None  # None: no Pokémon selected yet (placeholder)


@dataclass(frozen=True)
class TeamDefenseTable:
    """Rows: attacking types. Columns: one per team slot, then the tally. A cell of None is a placeholder."""

    header: tuple[str, ...]
    rows: tuple[tuple[TypeBadge, tuple[str | None, ...]], ...]  # (attacking type, cells)


@dataclass(frozen=True)
class DraftView:
    game_name: str
    generation: int
    level: int
    iv: int
    stat_labels: tuple[str, ...]
    details: tuple[DetailSlot, ...]
    slots: tuple[PokemonSlot, ...]
    moves: tuple[MoveSlot, ...]
    # Grouped by where the GUI shows them: next to each move, next to each Pokémon, below the team.
    move_coverage: CoverageArea
    pokemon_coverage: tuple[CoverageArea, ...]
    team_coverage: tuple[CoverageArea, ...]
    # Defensive coverage content; placeholders until Pokémon can be selected.
    pokemon_defense: tuple[DefenseBucket, ...]
    team_defense: TeamDefenseTable

    @property
    def team_slots(self) -> tuple[PokemonSlot, ...]:
        return tuple(slot for slot in self.slots if not slot.is_option)

    @property
    def option_slots(self) -> tuple[PokemonSlot, ...]:
        return tuple(slot for slot in self.slots if slot.is_option)


def is_draft_supported(game: Game) -> bool:
    return game.generation in DRAFT_GENERATIONS


def build_draft_view(game: Game, ruleset: Ruleset, level: int) -> DraftView:
    team_slot_labels = tuple(f"Team {n}" for n in range(1, MAX_TEAM_SIZE + 1))
    return DraftView(
        game_name=game.name,
        generation=game.generation,
        level=level,
        iv=DEFAULT_IV,
        stat_labels=tuple(STAT_LABELS[stat] for stat in ruleset.stats),
        details=tuple(
            DetailSlot(label, game.generation >= introduced) for label, introduced in DETAIL_INTRODUCED.items()
        ),
        slots=tuple(PokemonSlot(label, False) for label in team_slot_labels)
        + tuple(PokemonSlot(f"Option {n}", True) for n in range(1, OPTION_SLOTS + 1)),
        moves=tuple(MoveSlot(f"Move {n}", False) for n in range(1, MAX_MOVES + 1))
        + tuple(MoveSlot(f"Option move {n}", True) for n in range(1, OPTION_MOVES + 1)),
        move_coverage=CoverageArea("Offensive", "Types this single move hits super effectively."),
        pokemon_coverage=(
            CoverageArea("Offensive", "Combined coverage of the 4 moves. Option moves excluded."),
            CoverageArea("Defensive", "Weaknesses and resistances from the Pokémon's types."),
        ),
        team_coverage=(
            CoverageArea("Offensive", "Combined coverage of all team moves. Option slots and option moves excluded."),
            CoverageArea("Defensive", "Weaknesses and resistances summed over the team. Option slots excluded."),
        ),
        pokemon_defense=pokemon_defense_view(None),
        team_defense=team_defense_view(None, ruleset.type_chart.types, team_slot_labels),
    )


def type_badge(type_: str) -> TypeBadge:
    abbreviation, color = TYPE_BADGES.get(type_, (type_[:3].upper(), UNKNOWN_TYPE_COLOR))
    return TypeBadge(abbreviation, type_.capitalize(), color)


def effect_of(multiplier: float) -> Effect:
    if multiplier == 0:
        return Effect.IMMUNE
    if multiplier < 1:
        return Effect.RESIST
    return Effect.WEAK if multiplier > 1 else Effect.NEUTRAL


def pokemon_defense_view(profile: DefensiveProfile | None) -> tuple[DefenseBucket, ...]:
    """One row per non-neutral multiplier, types in type chart order. Without a profile, every row is a placeholder."""
    buckets = []
    for value in DEFENSE_BUCKETS:
        badges = None
        if profile is not None:
            badges = tuple(type_badge(type_) for type_, factor in profile.multipliers.items() if factor == value)
        buckets.append(DefenseBucket(MULTIPLIER_LABELS[value], effect_of(value), badges))
    return tuple(buckets)


def team_defense_view(
    team: TeamDefense | None, types: Sequence[str], slot_labels: Sequence[str]
) -> TeamDefenseTable:
    """Attacking types as rows; each team member's multiplier, then how many members are weak, resist or are immune.

    Slots without a member stay placeholders. Without a team, the tally is a placeholder too.
    """
    members = team.members if team else ()
    rows = []
    for type_ in types:
        cells: list[str | None] = [
            MULTIPLIER_LABELS[members[i].multipliers[type_]] if i < len(members) else None
            for i in range(len(slot_labels))
        ]
        if team is None:
            cells += [None] * len(TALLY_LABELS)
        else:
            tally = team.tally[type_]
            cells += [str(tally.weak), str(tally.resistant), str(tally.immune)]
        rows.append((type_badge(type_), tuple(cells)))
    return TeamDefenseTable(("Attacking type", *slot_labels, *TALLY_LABELS), tuple(rows))
