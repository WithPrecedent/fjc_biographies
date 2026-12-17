"""The munger that writes judges' names in other ways.

Contents:
    AddNameVariations: adds a column for each way of writing judges' names.

"""

from __future__ import annotations

import dataclasses
from typing import Any

import amos
import pandas as pd

from . import names


@dataclasses.dataclass
class AddNameVariations(amos.mungers.Munger):
    """Adds a column for each way of writing judges' names.

    Each judge's name is written twelve ways, for matching it against
    opinions and other datasets: first, middle, and last names; with the
    middle initial; without the middle name; each with and without the
    suffix; and, for the FJC's names with letters in square brackets, both
    with the brackets removed ("Robert Lanier Anderson") and with the
    bracketed letters replaced by a period ("R. Lanier Anderson"). The
    columns (such as "name_first_middle_last") are described in `names`,
    and come after "suffix".

    Wraps:
        `names.add_permutations`.

    """

    """ Required Methods """

    def munge(self, data: pd.DataFrame, **kwargs: Any) -> pd.DataFrame:
        """Returns the roster with each way of writing each judge's name.

        Args:
            data: a roster, with a row for each appointment or each judge.
            **kwargs: not used.

        Returns:
            The roster with the columns of `names.columns()` after "suffix".
                Columns that it has already are written again.

        Raises:
            KeyError: if `data` lacks "first_name", "middle_name",
                "last_name", or "suffix".

        """
        kept = data.drop(
            columns = [c for c in names.columns() if c in data.columns])
        return names.add_permutations(kept)
