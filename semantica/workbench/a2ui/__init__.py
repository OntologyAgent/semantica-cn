"""A2UI v1.0 integration for the workbench (WP05).

The catalog (:file:`semantica/workbench/a2ui/catalog.json` plus any
:file:`a2ui/cards/*.json`) is the one source of truth between the agent and
the renderer. :mod:`loader` merges it, :mod:`core` hashes and builds protocol
messages, :mod:`consistency` checks the merged catalog against the renderer's
registry, and :mod:`semantica.workbench.routes.a2ui` serves it.
"""

from __future__ import annotations
