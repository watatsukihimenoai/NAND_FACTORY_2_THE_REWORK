"""Helpers for organizing packet definitions into user-defined categories."""

from collections import defaultdict


UNCATEGORIZED_CATEGORY = "Uncategorized"


def normalize_category(value: str | None) -> str:
    """Return a clean category name, using a fallback when empty."""
    if not isinstance(value, str):
        return UNCATEGORIZED_CATEGORY

    value = value.strip()
    return value or UNCATEGORIZED_CATEGORY


def group_by_category(definitions):
    """Group packet definitions by category, sorted for browser display."""
    groups = defaultdict(list)

    for definition in definitions:
        category = normalize_category(
            getattr(definition, "category", None)
        )
        groups[category].append(definition)

    return {
        category: sorted(
            packets,
            key=lambda packet: (
                packet.name.casefold(),
                packet.id,
            ),
        )
        for category, packets in sorted(
            groups.items(),
            key=lambda item: item[0].casefold(),
        )
    }