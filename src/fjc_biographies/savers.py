"""Savers of a roster of judges as a CSV file.

`SaveByJudge` saves a roster with a row for each judge, as
"judge_roster.csv", and `SaveByAppointment` one with a row for each
appointment, as "judge_appointment_roster.csv". Each reshapes the roster
first if it is in the other form (see `shapers`), but the dataset that the
workflow goes on with is not changed. They are `amos` techniques, which a
settings file names as "save_by_judge" and "save_by_appointment".

Contents:
    SaveByAppointment: saves a roster with a row for each appointment.
    SaveByJudge: saves a roster with a row for each judge.
    _DATE_FORMAT: how dates are written in the saved files.

"""

from __future__ import annotations

import dataclasses
import pathlib
from typing import Any, ClassVar

import amos
import pandas as pd

from . import shapers

# How dates are written in the saved files.
_DATE_FORMAT: str = '%Y-%m-%d'


@dataclasses.dataclass
class _SaveRoster(amos.savers.SaveData):
    """Base class for savers of a roster as a CSV file.

    A subclass sets `file_name` and `shaper`. Unlike `save_data`, only the
    table is saved (not the whole dataset, in a joblib file).

    """

    # The default name of the file, without its extension.
    file_name: ClassVar[str] = 'roster'
    # The shaper that gives the roster its form.
    shaper: ClassVar[type[amos.Shaper]] = shapers.ReshapeByJudge

    """ Required Methods """

    def save(
        self,
        item: amos.Dataset,
        folder: pathlib.Path,
        file_name: str,
        **kwargs: Any) -> list[pathlib.Path]:
        """Saves the roster as a CSV file.

        Dates are written as "YYYY-MM-DD", and missing values as blank
        cells, in UTF-8.

        Args:
            item: the roster to save. It is not changed.
            folder: the folder to save the file in.
            file_name: name of the file, without its extension.
            **kwargs: parameters for `pandas.DataFrame.to_csv`.

        Returns:
            The path of the saved file.

        """
        table: pd.DataFrame = self.shaper().shape(item.data.copy())
        path = folder / f'{file_name}.csv'
        settings: dict[str, Any] = {
            'index': False, 'encoding': 'utf-8',
            'date_format': _DATE_FORMAT, **kwargs}
        self._get_clerk().save(
            table, file_path = path, file_format = 'csv', **settings)
        return [path]

    """ Private Methods """

    def _file_name(self, file_name: str | None) -> str:
        """Returns the name of the file, with the label of any branch.

        Args:
            file_name: the name that the parameters give, if any.

        Returns:
            `file_name`, or else the class's `file_name`, followed (in a
                branch of an experiment) by the label of the branch.

        """
        return super()._file_name(file_name or self.file_name)


@dataclasses.dataclass
class SaveByJudge(_SaveRoster):
    """Saves a roster with a row for each judge, as "judge_roster.csv".

    A roster with a row for each appointment is saved with a row for each
    judge (see `ReshapeByJudge`). The "file_name" parameter names another
    file, and "folder" another folder (see `amos.Saver`).

    Wraps:
        `amos.savers.SaveData`, which finds the folder and records the file
        in the dataset's history.

    """

    file_name: ClassVar[str] = 'judge_roster'
    shaper: ClassVar[type[amos.Shaper]] = shapers.ReshapeByJudge


@dataclasses.dataclass
class SaveByAppointment(_SaveRoster):
    """Saves a roster with a row for each appointment.

    The file is "judge_appointment_roster.csv". A roster with a row for each
    judge is saved with a row for each appointment (see
    `ReshapeByAppointment`). The "file_name" parameter names another file,
    and "folder" another folder (see `amos.Saver`).

    Wraps:
        `amos.savers.SaveData`, which finds the folder and records the file
        in the dataset's history.

    """

    file_name: ClassVar[str] = 'judge_appointment_roster'
    shaper: ClassVar[type[amos.Shaper]] = shapers.ReshapeByAppointment
