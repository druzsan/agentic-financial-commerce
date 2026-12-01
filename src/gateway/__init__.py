"""Agent gateway of a fund company: the provider side.

Layers, from the inside out:

- ``domain``: states, rules and audit records. Pure code without I/O.
- ``application``: use cases that combine the domain with the outside world through ports.
- ``ports``: interfaces to everything outside (storage, wallet, screening, depot system).
- ``adapters``: implementations of the ports and of agent protocols.

Nothing in ``domain`` or ``application`` knows an agent protocol or a database.
"""
