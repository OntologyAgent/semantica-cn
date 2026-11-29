"""Domain rules of the workbench: pure functions and data classes.

Import the module you need (``from semantica.workbench.domain.proposal_state
import transition``); importing this package loads nothing. Nothing under
``domain/`` touches a database, a file or a repository — the service layer
reads facts inside one transaction, calls these rules, and writes the result.
"""
