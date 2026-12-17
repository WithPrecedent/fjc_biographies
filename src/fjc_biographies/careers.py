"""The parser that makes fields from judges' professional careers.

`ParseCareer` applies a rulebook to the "career" column of a roster (each
judge's professional career, one position on each line, which
`parser.build_roster` makes). The rulebook is a CSV file of regular
expressions in the format of `amos` (see `amos.parsers.ParseAll`), so
fields can be added or changed in a spreadsheet, without changing
fjc_biographies. The built-in rulebook, "employment.csv" in
fjc_biographies' "instructions" folder, flags whether each judge was a
prosecutor, public defender, law clerk, Supreme Court clerk, solicitor
general, or law professor.

Contents:
    ParseCareer: makes fields from each judge's professional career.
    _RULES: the path of the built-in rulebook.

"""

from __future__ import annotations

import dataclasses
import pathlib
from typing import Any, ClassVar

import amos
import pandas as pd

# The built-in rulebook of the fields of judges' careers.
_RULES: pathlib.Path = (
    pathlib.Path(__file__).parent / 'instructions' / 'employment.csv')
# The column of a roster with each judge's professional career.
_CAREER: str = 'career'


@dataclasses.dataclass
class ParseCareer(amos.parsers.ParseAll):
    """Makes fields from each judge's professional career.

    The rules are those of "employment.csv" in fjc_biographies'
    "instructions" folder, unless the "rules" parameter names others (a CSV
    file of rules, a folder of them, or any other source that
    `amos.parsers.Rulebook.create` accepts). The built-in rules make
    "prosecutor", "public_defender", "law_clerk", "supreme_court_clerk",
    "solicitor_general", and "law_professor", each TRUE if any position of
    the judge's career is of that kind. A judge with no career in the FJC's
    file has no positions, so each of these is FALSE.

    Wraps:
        `amos.parsers.ParseAll`, which applies the rules.

    """

    rules: ClassVar[Any] = _RULES

    """ Required Methods """

    def parse(
        self,
        data: pd.DataFrame,
        *,
        rules: Any = None,
        column: str = _CAREER,
        **kwargs: Any) -> pd.DataFrame:
        """Applies the rules to each judge's career.

        Args:
            data: a roster with a "career" column, as `parser.build_roster`
                makes it from the file of professional careers.
            rules: the rules to apply (see `amos.parsers.Rulebook.create`).
                Defaults to None, which applies the built-in rules.
            column: the column of text that rules with a blank "target"
                search. Defaults to "career".
            **kwargs: not used.

        Returns:
            The roster, with the columns that the rules make.

        Raises:
            KeyError: if `data` has no `column`.

        """
        if column not in data.columns:
            message = (
                f'the roster has no {column!r} column: make it with '
                f'`build_roster` and the file of professional careers')
            raise KeyError(message)
        # A judge with no career is searched as having no positions, and
        # keeps a missing career.
        career = data[column]
        data[column] = career.fillna('')
        parsed = super().parse(data, rules = rules, column = column, **kwargs)
        parsed[column] = career
        return parsed
