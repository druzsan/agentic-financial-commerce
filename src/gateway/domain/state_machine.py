"""A state machine as a table of allowed transitions.

The table is the whole process definition: a pair of (state, event) that is not in the table
is not allowed. This is what stops an agent from skipping a step.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum


class InvalidTransition(Exception):
    """An event arrived in a state that does not allow it."""

    def __init__(self, state: Enum, event: Enum) -> None:
        super().__init__(f"{event.value!r} is not allowed in state {state.value!r}")
        self.state = state
        self.event = event


@dataclass(frozen=True)
class StateMachine[S: Enum, E: Enum]:
    transitions: Mapping[tuple[S, E], S]

    def next_state(self, state: S, event: E) -> S:
        try:
            return self.transitions[(state, event)]
        except KeyError:
            raise InvalidTransition(state, event) from None

    def allowed_events(self, state: S) -> frozenset[E]:
        return frozenset(event for (source, event) in self.transitions if source == state)
