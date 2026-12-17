"""Shapers that turn a roster of judges from one form into the other.

A roster that `parser.build_roster` makes has a row for each appointment:
each court that each judge has served on. `ReshapeByJudge` gives it a row
for each judge, as the FJC's own export "organized by judge" does, and
`ReshapeByAppointment` undoes it. They are `amos` techniques, which a
settings file names as "reshape_by_judge" and "reshape_by_appointment":

```python
import amos
import fjc_biographies

roster = amos.Dataset.create(fjc_biographies.build_roster(...))
by_judge = fjc_biographies.ReshapeByJudge().apply(roster)
```

Each also reshapes a `DataFrame` with its `shape` method.

Contents:
    ReshapeByAppointment: gives a roster a row for each appointment.
    ReshapeByJudge: gives a roster a row for each judge.
    _BY_APPOINTMENT: the columns of a roster that describe an appointment.
    _ROSTER_ORDER: the order of the columns of a roster by appointment.

"""

from __future__ import annotations

import dataclasses
import re
from collections.abc import Sequence
from typing import Any

import amos
import pandas as pd

from . import names

# The columns of a roster that describe one of a judge's appointments (and so
# can differ between a judge's rows), in the order that `ReshapeByJudge`
# numbers them. Every other column describes the judge.
_BY_APPOINTMENT: tuple[str, ...] = (
    'sequence', 'court', 'court_type', 'circuit_num', 'start_date',
    'end_date', 'senior_date', 'start_year', 'end_year', 'senior_year',
    'president', 'party', 'aba_rating', 'recess', 'senate_vote', 'jcs',
    'jcs_source', 'mq_first', 'mq_last', 'mq_mean', 'mq_terms')
# The column that `ReshapeByJudge` adds: how many appointments a judge has.
_COUNT: str = 'appointments'
# The order of the columns of a roster with a row for each appointment, as
# `parser.build_roster` and the other techniques make them. Any other column
# comes after these.
_ROSTER_ORDER: tuple[str, ...] = (
    'nid', 'judge', 'last_name', 'first_name', 'middle_name', 'suffix',
    *names.columns(), 'sequence', 'court', 'court_type', 'circuit_num',
    'start_date', 'end_date', 'senior_date', 'start_year', 'end_year',
    'senior_year', 'birth_year', 'president', 'party', 'aba_rating', 'recess',
    'senate_vote', 'jcs', 'jcs_source', 'mq_first', 'mq_last', 'mq_mean',
    'mq_terms', 'woman', 'minority', 'career')
# The column that numbers each judge's appointments while reshaping.
_PLACE: str = '_place'
# The end of the name of a numbered column, such as "_2" in "court_2".
_NUMBERED: re.Pattern[str] = re.compile(r'^(.+)_(\d+)$')


@dataclasses.dataclass
class ReshapeByJudge(amos.shapers.LongToWide):
    """Gives a roster a row for each judge.

    The columns that describe the judge (such as the judge's name,
    "birth_year", "woman", and the fields of the judge's career) are given
    once. "appointments" is how many courts the judge has served on. Then
    the columns that describe an appointment (such as "court",
    "start_date", and "party") are given for each, numbered in the order of
    the judge's service: "court_1", "start_date_1", ..., "court_2", and so
    on. They are missing for a judge with fewer appointments than the most
    that any judge has. A roster that already has a row for each judge is
    not changed.

    Wraps:
        `amos.shapers.LongToWide`, which spreads each judge's appointments
        into numbered columns.

    """

    """ Required Methods """

    def shape(self, data: pd.DataFrame, **kwargs: Any) -> pd.DataFrame:
        """Returns the roster with a row for each judge.

        Args:
            data: a roster with a row for each appointment, as
                `parser.build_roster` makes it, in the order of each judge's
                service.
            **kwargs: not used.

        Returns:
            The roster with a row for each judge, in the order that the
                judges first appear in `data`.

        Raises:
            KeyError: if `data` lacks "nid" or "court".

        """
        if is_by_judge(data):
            return data
        _require(data, ['nid', 'court'])
        roster = data.dropna(subset = ['nid']).reset_index(drop = True)
        fields = [c for c in _BY_APPOINTMENT if c in roster.columns]
        personal = [c for c in roster.columns if c not in _BY_APPOINTMENT]
        judges = roster[personal].drop_duplicates('nid').reset_index(
            drop = True)
        counts = roster.groupby('nid', sort = False).size()
        judges[_COUNT] = judges['nid'].map(counts).astype('int64')
        # A boolean column gets missing values for the judges with fewer
        # appointments, so it is made one that can have them.
        appointed = roster[['nid', *fields]].astype({
            c: 'boolean' for c in fields if roster[c].dtype == bool})
        appointed[_PLACE] = roster.groupby('nid').cumcount() + 1
        wide = super().shape(
            appointed, names = _PLACE, stubs = fields, ids = 'nid')
        most = int(appointed[_PLACE].max() or 0)
        numbered = [
            f'{field}_{number}' for number in range(1, most + 1)
            for field in fields]
        wide = wide.set_index('nid').reindex(columns = numbered)
        # Each numbered column keeps the type of the column it came from.
        wide = wide.astype({
            f'{field}_{number}': appointed[field].dtype
            for number in range(1, most + 1) for field in fields})
        return judges.merge(
            wide, left_on = 'nid', right_index = True, how = 'left')


@dataclasses.dataclass
class ReshapeByAppointment(amos.shapers.WideToLong):
    """Gives a roster a row for each appointment.

    It undoes `ReshapeByJudge`: each judge's numbered columns ("court_1",
    "court_2", and so on) become a row for each of the judge's
    appointments, with the judge's other columns repeated on each.
    "appointments" is left out, and so are the empty places of judges with
    fewer appointments than the most that any judge has. A roster that
    already has a row for each appointment is not changed.

    Wraps:
        `amos.shapers.WideToLong`, which stacks the numbered columns.

    """

    """ Required Methods """

    def shape(self, data: pd.DataFrame, **kwargs: Any) -> pd.DataFrame:
        """Returns the roster with a row for each appointment.

        Args:
            data: a roster with a row for each judge, as `ReshapeByJudge`
                makes it.
            **kwargs: not used.

        Returns:
            The roster with a row for each appointment, sorted by judge and
                then by the order of the judge's service.

        Raises:
            KeyError: if `data` lacks "nid".

        """
        if not is_by_judge(data):
            return data
        _require(data, ['nid'])
        stubs = numbered_fields(data)
        # "court_type_1" also begins with "court_", so the numbers are put
        # after a separator that no name of a column has.
        renamed = {
            f'{stub}_{number}': f'{stub}__{number}'
            for stub in stubs for number in _numbers(data, stub)}
        wide = data.drop(columns = [_COUNT], errors = 'ignore').rename(
            columns = renamed)
        long = super().shape(
            wide, stubs = stubs, name = _PLACE, separator = '__')
        filled = long[stubs].notna().any(axis = 1)
        long = long[filled].sort_values(['nid', _PLACE], kind = 'stable')
        long = long.drop(columns = [_PLACE]).reset_index(drop = True)
        # Each field keeps the type of its numbered columns.
        long = long.astype({
            stub: data[f'{stub}_{_numbers(data, stub)[0]}'].dtype
            for stub in stubs})
        return long[_ordered(list(long.columns))]


""" Public Functions """


def is_by_judge(data: pd.DataFrame) -> bool:
    """Returns whether a roster has a row for each judge.

    Args:
        data: a roster.

    Returns:
        Whether it has the numbered columns of `ReshapeByJudge` (such as
            "court_1") in place of those of an appointment (such as
            "court").

    """
    return 'court' not in data.columns and 'court_1' in data.columns


def numbered_fields(data: pd.DataFrame) -> list[str]:
    """Returns the fields of appointments in a roster with a row for each judge.

    Args:
        data: a roster with a row for each judge.

    Returns:
        The names of the fields that have numbered columns (such as "court"
            for "court_1"), in the order of `_BY_APPOINTMENT`.

    """
    return [
        field for field in _BY_APPOINTMENT if f'{field}_1' in data.columns]


def numbered_columns(data: pd.DataFrame, field: str) -> list[str]:
    """Returns the columns of a field of the appointments of each judge.

    Args:
        data: a roster.
        field: the name of a field of an appointment, such as "court".

    Returns:
        `[field]` for a roster with a row for each appointment, or the
            field's numbered columns ("court_1", "court_2", ...) for one
            with a row for each judge.

    """
    if field in data.columns:
        return [field]
    return [f'{field}_{number}' for number in _numbers(data, field)]


""" Private Functions """


def _numbers(data: pd.DataFrame, field: str) -> list[int]:
    """Returns the numbers of a field's numbered columns, in order.

    Args:
        data: a roster with a row for each judge.
        field: the name of a field of an appointment, such as "court".

    Returns:
        The numbers after the field's name (1, 2, ...), in order.

    """
    found = []
    for column in data.columns:
        match = _NUMBERED.match(str(column))
        if match and match.group(1) == field:
            found.append(int(match.group(2)))
    return sorted(found)


def _ordered(columns: Sequence[str]) -> list[str]:
    """Returns the columns of a roster in the order of `_ROSTER_ORDER`.

    Args:
        columns: the columns of a roster with a row for each appointment.

    Returns:
        The columns of `_ROSTER_ORDER` that are in `columns`, in its order,
            and then the rest, in their order.

    """
    known = [c for c in _ROSTER_ORDER if c in columns]
    return [*known, *(c for c in columns if c not in known)]


def _require(data: pd.DataFrame, columns: Sequence[str]) -> None:
    """Raises an error if a roster lacks columns.

    Args:
        data: the roster.
        columns: names of the columns that are needed.

    Raises:
        KeyError: if a column is missing.

    """
    missing = [c for c in columns if c not in data.columns]
    if missing:
        message = (
            f'a roster needs the columns {missing}, which it does not have: '
            f'make it with `build_roster`')
        raise KeyError(message)
