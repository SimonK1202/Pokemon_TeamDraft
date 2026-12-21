"""Team draft screen: one row per Pokémon, coverage next to what it belongs to. Display only; content comes from reporting."""

import streamlit as st

from teamdraft.reporting.team_draft import (
    CoverageArea,
    DefenseBucket,
    DraftView,
    Effect,
    PokemonSlot,
    TeamDefenseTable,
    TypeBadge,
)

EMPTY = "–"
PICTURE_HEIGHT = 96

# Semi-transparent tints, so they read on light and dark Streamlit themes alike.
EFFECT_TINTS = {
    Effect.WEAK: "rgba(230, 57, 70, 0.40)",
    Effect.RESIST: "rgba(46, 160, 67, 0.40)",
    Effect.IMMUNE: "rgba(120, 120, 120, 0.60)",
    Effect.NEUTRAL: "transparent",
}
BADGE_STYLE = (
    "display:inline-block; min-width:2.6em; padding:1px 4px; border-radius:4px; "
    "font-size:0.75rem; font-weight:700; text-align:center; letter-spacing:0.03em"
)
LABEL_STYLE = (
    "display:inline-block; min-width:2.4em; padding:1px 4px; border-radius:4px; "
    "font-size:0.8rem; font-weight:700; text-align:center"
)


def render_team_draft(view: DraftView) -> None:
    st.header(f"Team draft – {view.game_name}")
    st.caption(f"Level {view.level}, IV {view.iv} for all stats. Everything below is a placeholder for now.")

    st.subheader("Team")
    for slot in view.team_slots:
        _render_row(view, slot)
    st.subheader("Option slots")
    st.caption("Bench Pokémon that can easily be swapped in. Not part of team coverage.")
    for slot in view.option_slots:
        _render_row(view, slot)

    # Stacked, not side by side: the defensive table has a column per team slot and needs the full width.
    st.subheader("Team coverage")
    offensive, defensive = view.team_coverage
    _render_coverage_box(offensive)
    _render_coverage_box(defensive, _team_defense_table(view.team_defense))


def _render_row(view: DraftView, slot: PokemonSlot) -> None:
    with st.container(border=True):
        picture, build, moves, coverage = st.columns([1, 2, 4, 2])
        with picture:
            st.markdown(f"**{slot.label}**")
            with st.container(height=PICTURE_HEIGHT, border=True):
                st.caption("Picture")
        with build:
            st.markdown(f"Pokémon {EMPTY}")
            st.markdown(_stats_table(view))
            st.markdown(_details_list(view))
        with moves:
            st.markdown(_moves_table(view))
        with coverage:
            offensive, defensive = view.pokemon_coverage
            _render_coverage_box(offensive)
            _render_coverage_box(defensive, _defense_rows(view.pokemon_defense))


def _stats_table(view: DraftView) -> str:
    header = "| " + " | ".join(view.stat_labels) + " |"
    divider = "|" + "---|" * len(view.stat_labels)
    values = "| " + " | ".join(EMPTY for _ in view.stat_labels) + " |"
    return "\n".join((header, divider, values))


def _details_list(view: DraftView) -> str:
    return "\n".join(
        f"- **{detail.label}:** {EMPTY}" if detail.available else f"- **{detail.label}:** *not in Gen {view.generation}*"
        for detail in view.details
    )


def _moves_table(view: DraftView) -> str:
    # Each move gets its own offensive coverage cell; option moves in italics, so they read as "not counted".
    lines = [f"| Move | {view.move_coverage.label} coverage |", "|---|---|"]
    for move in view.moves:
        label = f"*{move.label}*" if move.is_option else move.label
        lines.append(f"| {label}: {EMPTY} | {EMPTY} |")
    return "\n".join(lines)


def _badge(badge: TypeBadge) -> str:
    return (
        f'<span title="{badge.name}" style="{BADGE_STYLE}; background:{badge.color}; '
        f'color:{_text_color(badge.color)}">{badge.abbreviation}</span>'
    )


def _text_color(background: str) -> str:
    # Light badges (Electric, Ice, ...) need dark text to stay readable.
    red, green, blue = (int(background[i : i + 2], 16) for i in (1, 3, 5))
    return "#222" if 0.299 * red + 0.587 * green + 0.114 * blue > 160 else "#fff"


def _defense_rows(buckets: tuple[DefenseBucket, ...]) -> str:
    """One row per multiplier: tinted label in a fixed column, then the badges, left aligned and wrapping."""
    rows = []
    for bucket in buckets:
        if bucket.badges:
            content = "".join(_badge(badge) for badge in bucket.badges)
        else:
            content = f'<span style="opacity:0.45">{EMPTY}</span>'
        rows.append(
            f'<span style="{LABEL_STYLE}; background:{EFFECT_TINTS[bucket.effect]}">{bucket.label}</span>'
            f'<div style="display:flex; flex-wrap:wrap; gap:3px; align-items:center">{content}</div>'
        )
    # A two-column grid keeps every label the same width, so all badge rows start at the same x position.
    return (
        '<div style="display:grid; grid-template-columns:auto 1fr; gap:4px 6px; align-items:start; '
        'justify-items:start">' + "".join(rows) + "</div>"
    )


def _team_defense_table(table: TeamDefenseTable) -> str:
    lines = ["| " + " | ".join(table.header) + " |", "|" + "---|" * len(table.header)]
    for badge, cells in table.rows:
        lines.append(f"| {_badge(badge)} | " + " | ".join(cell or EMPTY for cell in cells) + " |")
    return "\n".join(lines)


def _render_coverage_box(area: CoverageArea, content: str = EMPTY) -> None:
    with st.container(border=True):
        st.markdown(f"**{area.label} coverage**")
        st.caption(area.description)
        # HTML is needed for the type badges. All content is built from our own data, never from user input.
        st.markdown(content, unsafe_allow_html=True)
