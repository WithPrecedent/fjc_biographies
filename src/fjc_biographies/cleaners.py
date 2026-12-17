"""Cleaners that select the judges of a roster.

Each cleaner keeps the appointments of a roster that meet a condition: on
one or more circuits (`FilterCircuits`), during a range of dates
(`FilterDates`), or at one or more levels of the federal courts
(`FilterLevel`). They are `amos` techniques, which a settings file names
as "filter_circuits", "filter_dates", and "filter_level".

A roster with a row for each appointment keeps the rows that meet the
condition. A roster with a row for each judge (see `ReshapeByJudge`) keeps
the judges with any appointment that meets it, with all of their
appointments.

Contents:
    FilterCircuits: keeps the appointments to courts of one or more
        circuits.
    FilterDates: keeps the appointments of judges who were on the bench
        during a range of dates.
    FilterLevel: keeps the appointments to courts at one or more levels.
    _CIRCUIT_NAMES: the number of each circuit, by the words that can name
        it.
    _LEVELS: the level of the federal courts of each type of court.
    _MISSING_LEVELS: levels of the federal courts that the FJC's directory
        does not cover.

"""

from __future__ import annotations

import abc
import dataclasses
from collections.abc import Sequence
from typing import Any

import amos
import numpy as np
import pandas as pd

from . import options, shapers

# The number of each circuit, by the words (in lower case) that can name it.
_CIRCUIT_NAMES: dict[str, int] = {
    **{name.lower(): number
       for name, number in options._APPEALS_CIRCUITS.items()},
    'd.c.': 12, 'dc': 12, 'fed': 13}
# The level of the federal courts of each of the FJC's types of courts. Any
# other type of court (the FJC's "Other") is "other".
_LEVELS: dict[str, str] = {
    'Supreme Court': 'supreme',
    'U.S. Court of Appeals': 'circuit',
    'U.S. Circuit Court (1801-1802)': 'circuit',
    'U.S. Circuit Court (1869-1911)': 'circuit',
    'U.S. Circuit Court (other)': 'circuit',
    'U.S. District Court': 'district'}
# Levels of the federal courts whose judges are not Article III judges, so
# the FJC's directory does not have them.
_MISSING_LEVELS: frozenset[str] = frozenset({'bankruptcy', 'magistrate'})


@dataclasses.dataclass
class _FilterAppointments(amos.cleaners.Cleaner, abc.ABC):
    """Base class for cleaners that keep the appointments of a roster.

    A subclass writes a `keeps` method, which says which appointments meet
    its condition, given the columns of each field of an appointment.

    """

    """ Required Methods """

    @abc.abstractmethod
    def keeps(
        self,
        data: pd.DataFrame,
        number: int | None,
        **kwargs: Any) -> np.ndarray:
        """Returns whether each row's appointment meets the condition.

        Args:
            data: the roster.
            number: the number of the appointment of a roster with a row for
                each judge (1 for "court_1"), or None for a roster with a
                row for each appointment.
            **kwargs: the parameters of the condition.

        Returns:
            A boolean array with a value for each row.

        """

    def clean(self, data: pd.DataFrame, **kwargs: Any) -> pd.DataFrame:
        """Keeps the appointments that meet the condition.

        Args:
            data: a roster, with a row for each appointment or each judge.
            **kwargs: the parameters of the condition.

        Returns:
            The rows of `data` with an appointment that meets the condition.

        """
        if not shapers.is_by_judge(data):
            return data[self.keeps(data, None, **kwargs)]
        numbers = range(1, len(shapers.numbered_columns(data, 'court')) + 1)
        kept = np.zeros(len(data), dtype = bool)
        for number in numbers:
            kept |= self.keeps(data, number, **kwargs)
        return data[kept]


@dataclasses.dataclass
class FilterCircuits(_FilterAppointments):
    """Keeps the appointments to courts of one or more circuits.

    The circuit of a court of appeals is its own, and that of a district
    court is the circuit of its state now ("circuit_num" of the roster). The
    other courts, including the Supreme Court, are in no circuit, so they
    are left out.

    """

    """ Required Methods """

    def keeps(
        self,
        data: pd.DataFrame,
        number: int | None,
        circuits: Sequence[int | str] | int | str | None = None,
        **kwargs: Any) -> np.ndarray:
        """Returns whether each row's appointment is to a court of `circuits`.

        Args:
            data: the roster.
            number: the number of the appointment of a roster with a row for
                each judge, or None for a roster with a row for each
                appointment.
            circuits: the circuits: their numbers (1 to 11, 12 for the D.C.
                Circuit, and 13 for the Federal Circuit) or names ("first",
                "First Circuit", "D.C.", or "Federal"). Defaults to None,
                which keeps every appointment.
            **kwargs: not used.

        Returns:
            A boolean array with a value for each row.

        Raises:
            KeyError: if the roster has no "circuit_num".
            ValueError: if a circuit is not one of these.

        """
        if circuits is None:
            return np.ones(len(data), dtype = bool)
        column = _column(data, 'circuit_num', number)
        wanted = [circuit_number(c) for c in _listify(circuits)]
        found: np.ndarray = data[column].isin(wanted).fillna(
            value = False).to_numpy(dtype = bool)
        return found


@dataclasses.dataclass
class FilterDates(_FilterAppointments):
    """Keeps the appointments of judges who were on the bench during dates.

    An appointment is kept if any part of its service was in the range of
    dates: it began on or before the last date, and ended (or has not
    ended) on or after the first. Service on senior status counts, unless
    "active_only" is set, in which case service ends when the judge took
    senior status.

    """

    """ Required Methods """

    def keeps(
        self,
        data: pd.DataFrame,
        number: int | None,
        start: Any = None,
        end: Any = None,
        active_only: bool = False,
        **kwargs: Any) -> np.ndarray:
        """Returns whether each row's judge was on the bench during the dates.

        Args:
            data: the roster.
            number: the number of the appointment of a roster with a row for
                each judge, or None for a roster with a row for each
                appointment.
            start: the first date of the range: a date, text that names one
                (such as "1980-01-01"), or a year (1980 is January 1, 1980).
                Defaults to None, in which case the range has no beginning.
            end: the last date of the range, in the same forms (1990 is
                December 31, 1990). Defaults to None, in which case the range
                has no end.
            active_only: whether only active service counts, so service ends
                on the date the judge took senior status. Defaults to False.
            **kwargs: not used.

        Returns:
            A boolean array with a value for each row.

        Raises:
            KeyError: if the roster has no "start_date", "end_date", or
                (with `active_only`) "senior_date".
            ValueError: if `start` or `end` is not a date, or `start` is
                after `end`.

        """
        first = _date(start, last = False)
        last = _date(end, last = True)
        if first is not None and last is not None and first > last:
            message = f'the start of the dates ({start}) is after the end ({end})'
            raise ValueError(message)
        began = data[_column(data, 'start_date', number)]
        ended = data[_column(data, 'end_date', number)]
        if active_only:
            ended = data[_column(data, 'senior_date', number)].fillna(ended)
        kept = began.notna()
        if last is not None:
            kept &= began <= last
        if first is not None:
            kept &= ended.isna() | (ended >= first)
        found: np.ndarray = kept.to_numpy(dtype = bool)
        return found


@dataclasses.dataclass
class FilterLevel(_FilterAppointments):
    """Keeps the appointments to courts at one or more levels.

    The levels are:

    | Level | Courts |
    | --- | --- |
    | `supreme` | The Supreme Court. |
    | `circuit` | The U.S. Courts of Appeals and the U.S. Circuit Courts that came before them (1801-1802 and 1869-1911, and the rest of the "U.S. Circuit Court (other)"). |
    | `district` | The U.S. District Courts. |
    | `other` | Every other court, such as the Court of International Trade, the Customs Court, and the Court of Claims. |

    The FJC's directory has only Article III judges, so there are no
    bankruptcy or magistrate judges in it.

    """

    """ Required Methods """

    def keeps(
        self,
        data: pd.DataFrame,
        number: int | None,
        levels: Sequence[str] | str | None = None,
        **kwargs: Any) -> np.ndarray:
        """Returns whether each row's appointment is to a court at `levels`.

        Args:
            data: the roster.
            number: the number of the appointment of a roster with a row for
                each judge, or None for a roster with a row for each
                appointment.
            levels: the levels: "supreme", "circuit", "district", or
                "other". Defaults to None, which keeps every appointment.
            **kwargs: not used.

        Returns:
            A boolean array with a value for each row.

        Raises:
            KeyError: if the roster has no "court_type".
            ValueError: if a level is not one of these.

        """
        if levels is None:
            return np.ones(len(data), dtype = bool)
        wanted = {_level(level) for level in _listify(levels)}
        kinds = data[_column(data, 'court_type', number)]
        found = kinds.map(lambda kind: _LEVELS.get(kind, 'other')).where(
            kinds.notna())
        kept: np.ndarray = found.isin(wanted).to_numpy(dtype = bool)
        return kept


""" Public Functions """


def circuit_number(circuit: int | str) -> int:
    """Returns the number of a circuit.

    Args:
        circuit: its number (1 to 13, as a number or text) or its name, with
            or without "Circuit" (such as "first", "Eleventh Circuit",
            "D.C.", "District of Columbia", or "Federal").

    Returns:
        Its number: 1 to 11, 12 for the D.C. Circuit, and 13 for the Federal
            Circuit.

    Raises:
        ValueError: if `circuit` is not a circuit.

    """
    text = str(circuit).strip().lower().removesuffix('circuit').strip()
    number = int(text) if text.isdigit() else _CIRCUIT_NAMES.get(text)
    if number is None or not 1 <= number <= 13:
        message = (
            f'{circuit!r} is not a circuit: name one by its number (1 to 13) '
            f'or name (such as "first", "D.C.", or "Federal")')
        raise ValueError(message)
    return number


""" Private Functions """


def _column(data: pd.DataFrame, field: str, number: int | None) -> str:
    """Returns the column of a field of an appointment.

    Args:
        data: the roster.
        field: the name of the field, such as "court_type".
        number: the number of the appointment of a roster with a row for each
            judge, or None for a roster with a row for each appointment.

    Returns:
        `field`, or the numbered column (such as "court_type_2").

    Raises:
        KeyError: if the roster does not have the column.

    """
    column = field if number is None else f'{field}_{number}'
    if column not in data.columns:
        message = (
            f'the roster needs the column {column!r}, which it does not have: '
            f'make it with `build_roster`')
        raise KeyError(message)
    return column


def _date(value: Any, *, last: bool) -> pd.Timestamp | None:
    """Returns a date that bounds a range.

    Args:
        value: a date, text that names one, a year, or None.
        last: whether the date ends the range, so that a year is its last
            day instead of its first.

    Returns:
        The date, or None if `value` is None.

    Raises:
        ValueError: if `value` is not a date.

    """
    if value is None:
        return None
    if isinstance(value, int) or (
        isinstance(value, str) and value.strip().isdigit()):
        year = int(value)
        return pd.Timestamp(year, 12, 31) if last else pd.Timestamp(year, 1, 1)
    try:
        return pd.Timestamp(value)
    except (TypeError, ValueError) as error:
        message = f'{value!r} is not a date (such as "1980-01-01" or 1980)'
        raise ValueError(message) from error


def _listify(value: Any) -> list[Any]:
    """Returns a value as a list.

    Args:
        value: one value, or a sequence of them.

    Returns:
        `value` in a list, or the values of a sequence that is not text.

    """
    if isinstance(value, str) or not isinstance(value, Sequence):
        return [value]
    return list(value)


def _level(level: str) -> str:
    """Returns a level of the federal courts in lower case.

    Args:
        level: the name of a level.

    Returns:
        The level, in lower case.

    Raises:
        ValueError: if `level` is not one of the levels of `FilterLevel`.

    """
    name = str(level).strip().lower()
    if name in _MISSING_LEVELS:
        message = (
            f'the FJC directory has only Article III judges, so there are no '
            f'{name} judges in it')
        raise ValueError(message)
    if name not in {*_LEVELS.values(), 'other'}:
        message = (
            f'{level!r} is not a level: use "supreme", "circuit", "district", '
            f'or "other"')
        raise ValueError(message)
    return name
