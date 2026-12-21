"""Defensive coverage (R12): how hard each attacking type hits one Pokémon, and the same summed over the team.

Type chart only: abilities, held items and moves are ignored.
Structure only so far: the two calculations raise NotImplementedError until they are written.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from teamdraft.domain.mechanics import TypeChart
from teamdraft.domain.species import Species

NOT_YET = "Defensive calculation is not implemented yet (structure only)."


@dataclass(frozen=True)
class DefensiveProfile:
    """Multiplier of every attacking type of the generation against one Pokémon: x0, x1/4, x1/2, x1, x2 or x4."""

    species: Species
    multipliers: Mapping[str, float]  # attacking type -> multiplier; one entry per type of the generation


@dataclass(frozen=True)
class TypeTally:
    """For one attacking type: how many team members it hits super effectively, resisted or not at all."""

    weak: int = 0  # x2 or x4
    resistant: int = 0  # x1/2 or x1/4
    immune: int = 0  # x0


@dataclass(frozen=True)
class TeamDefense:
    """Defensive coverage of the whole team: the members' profiles and a tally per attacking type."""

    members: tuple[DefensiveProfile, ...]
    tally: Mapping[str, TypeTally]  # attacking type -> counts; one entry per type of the generation


def defensive_profile(species: Species, chart: TypeChart) -> DefensiveProfile:
    """For each attacking type, multiply its factors against each of the species' types."""
    raise NotImplementedError(NOT_YET)


def team_defense(members: Sequence[DefensiveProfile], chart: TypeChart) -> TeamDefense:
    """Count per attacking type how many members are weak, resistant or immune.

    Pass the team members only: option slots are not part of team coverage (R5, R12).
    The chart gives the full type list, so an empty team still gets a (zero) tally for every type.
    """
    raise NotImplementedError(NOT_YET)
