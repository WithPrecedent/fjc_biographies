"""Downloads, parses, and exports the FJC's judge biographies in one step.

`run` saves the tidy table of each of the FJC's files (see `parser.tidy`)
and the roster in two formats, by appointment (see `parser.build_roster`)
and by judge (see `ReshapeByJudge`), as CSV files in the data folder:

    data_folder/
    ├── raw/                        the FJC's files, as they were downloaded
    ├── demographics.csv            the tidy table of each file, by its
    ├── service.csv                     category
    ├── ...
    ├── judge_appointment_roster.csv
    │                               a row for each court that each judge
    │                                   served on
    ├── judge_roster.csv            a row for each judge, with each of the
    │                                   judge's appointments numbered
    └── martin_quinn_terms.csv      with `martin_quinn`, each justice's
                                        Martin-Quinn score in each term

The roster has the fields of judges' careers (see `ParseCareer`), and
with `names`, the ways of writing judges' names (see `AddNameVariations`).
With `jcs` or `martin_quinn`, it has Judicial Common Space or Martin-Quinn
scores (see `scores`).

Contents:
    export: saves a table as a CSV file.
    run: downloads, parses, and exports the FJC's files.

"""

from __future__ import annotations

import logging
import pathlib
from typing import Any

import pandas as pd

from . import careers, downloader, mungers, parser, savers, scores, shapers

logger = logging.getLogger(__name__)


""" Public Functions """


def run(
    folder: pathlib.Path | str | None = None,
    *,
    update: bool = False,
    rules: Any = None,
    names: bool = False,
    jcs: bool | str = False,
    martin_quinn: bool | pathlib.Path | str = False,
    scores_folder: pathlib.Path | str | None = None) -> dict[
        str, pathlib.Path]:
    """Downloads, parses, and exports the FJC's files.

    Args:
        folder: the data folder. Defaults to None, in which case
            `downloader.data_folder()` is used.
        update: whether to download the files again even if they are there,
            to get the judges and corrections since they were downloaded.
            Defaults to False.
        rules: the rules that make the roster's fields about judges' careers
            (see `ParseCareer`), such as the path of a CSV file. Defaults to
            None, in which case the built-in rules are used.
        names: whether to add the ways of writing each judge's name (see
            `AddNameVariations`). Defaults to False.
        jcs: whether to add each appointment's Judicial Common Space score
            (see `scores.add_jcs`): False, True or "computed" for the
            computed scores, or "published" for the published scores where
            there are any. Defaults to False.
        martin_quinn: whether to add the justices' Martin-Quinn scores (see
            `scores.add_martin_quinn`) and export their scores in each term,
            or the path of the file of the scores ("justices.csv"), which is
            also used for the justices' Judicial Common Space scores.
            Defaults to False.
        scores_folder: the folder for the files that the scores come from.
            Defaults to None, in which case the data folder of
            judicial-common-space is used.

    Returns:
        The path of each CSV file that was saved, by its category, the
            paths of the roster as "judge_appointment_roster" and
            "judge_roster", and with `martin_quinn`, the path of the
            justices' scores in each term as "martin_quinn_terms".

    Raises:
        ValueError: if `jcs` is not one of these.

    Examples:
        >>> import fjc_biographies
        >>> fjc_biographies.run(update = True)  # doctest: +SKIP

    """
    published = _published(jcs)
    root = pathlib.Path(folder).expanduser() if folder else (
        downloader.data_folder())
    tables = parser.load_all(root, update = update)
    roster = parser.build_roster(
        tables['service'], tables['demographics'], tables['career'])
    roster = careers.ParseCareer().parse(roster, rules = rules)
    if names:
        roster = mungers.AddNameVariations().munge(roster)
    # A path names the file of Martin-Quinn scores, and True finds it.
    path = None if isinstance(martin_quinn, bool) else martin_quinn
    if jcs:
        roster = scores.add_jcs(
            roster, root, scores_folder = scores_folder, martin_quinn = path,
            published = published, update = update)
    terms = None
    if martin_quinn:
        terms = scores.martin_quinn_terms(
            root, scores_folder = scores_folder, martin_quinn = path,
            update = update and not jcs)
        roster = scores.add_martin_quinn(roster, terms = terms)
    tables[savers.SaveByAppointment.file_name] = roster
    tables[savers.SaveByJudge.file_name] = shapers.ReshapeByJudge().shape(
        roster)
    if terms is not None:
        tables['martin_quinn_terms'] = terms
    return {
        name: export(table, root / f'{name}.csv')
        for name, table in tables.items()}


def export(table: pd.DataFrame, path: pathlib.Path | str) -> pathlib.Path:
    """Saves a table as a CSV file.

    Dates are written as "YYYY-MM-DD", and missing values as blank cells.

    Args:
        table: the table.
        path: where to save it. Its folder is created if needed.

    Returns:
        The path the table was saved to.

    """
    saved = pathlib.Path(path).expanduser()
    saved.parent.mkdir(parents = True, exist_ok = True)
    table.to_csv(
        saved, index = False, encoding = 'utf-8', date_format = '%Y-%m-%d')
    logger.info('Saved %s rows to %s.', len(table), saved.name)
    return saved


""" Private Functions """


def _published(jcs: bool | str) -> bool:
    """Returns whether `run` uses the published Judicial Common Space scores.

    Args:
        jcs: the `jcs` argument of `run`.

    Returns:
        Whether it is "published".

    Raises:
        ValueError: if `jcs` is not a bool, "computed", or "published".

    """
    if isinstance(jcs, bool):
        return False
    if str(jcs).lower() not in ('computed', 'published'):
        message = f'jcs is {jcs!r}, not True, "computed", or "published"'
        raise ValueError(message)
    return str(jcs).lower() == 'published'
