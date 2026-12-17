"""Mergers that add scores of judges' ideology to a roster.

`AddJcs` adds each appointment's Judicial Common Space score, and `AddMq`
the Martin-Quinn scores of each appointment to the Supreme Court. They are
`amos` techniques, which a settings file names as "add_jcs" and "add_mq".
Each matches the scores to the roster's appointments by the FJC's "nid" and
"sequence" (see `amos.mergers.MergeKeys`), so a roster with a row for each
judge is given a row for each appointment while the scores are added, and
then a row for each judge again.

Contents:
    AddJcs: adds each appointment's Judicial Common Space score.
    AddMq: adds the Martin-Quinn scores of each appointment to the Supreme
        Court.

"""

from __future__ import annotations

import abc
import dataclasses
import pathlib
from typing import Any

import amos
import pandas as pd

from . import scores, shapers

# The sources of Judicial Common Space scores that `AddJcs` finds itself.
_JCS_SOURCES: tuple[str, ...] = ('computed', 'published')


@dataclasses.dataclass
class _AddScores(amos.mergers.MergeKeys, abc.ABC):
    """Base class for mergers that add scores to a roster's appointments.

    A subclass writes a `scores` method, which returns the table of scores
    that its "source" names.

    """

    """ Required Methods """

    @abc.abstractmethod
    def scores(
        self,
        source: Any,
        *,
        folder: pathlib.Path | str | None = None,
        scores_folder: pathlib.Path | str | None = None,
        martin_quinn: pathlib.Path | str | None = None,
        update: bool = False) -> Any:
        """Returns the table of scores, with "nid" and "sequence".

        Args:
            source: what the "source" parameter names.
            folder: the data folder with the FJC's files.
            scores_folder: the folder for the other files.
            martin_quinn: the path of the file of Martin-Quinn scores.
            update: whether to download the files again.

        Returns:
            The table of scores, or anything else that `amos.mergers.Merger`
                can read (such as the path of a file).

        """

    """ Public Methods """

    def apply(
        self,
        item: amos.Dataset,
        *,
        source: Any = None,
        folder: pathlib.Path | str | None = None,
        scores_folder: pathlib.Path | str | None = None,
        martin_quinn: pathlib.Path | str | None = None,
        update: bool = False,
        **kwargs: Any) -> amos.Dataset:
        """Adds the scores of each appointment of a roster.

        Args:
            item: a roster, with a row for each appointment or each judge.
            source: the scores (see the subclass). Defaults to None.
            folder: the data folder with the FJC's files. Defaults to None,
                in which case `downloader.data_folder()` is used.
            scores_folder: the folder for the other files. Defaults to None,
                in which case the data folder of judicial-common-space is
                used.
            martin_quinn: the path of the file of the justices'
                Martin-Quinn scores ("justices.csv"). Defaults to None, in
                which case it is downloaded if it is not there.
            update: whether to download the files again even if they are
                there. Defaults to False.
            **kwargs: other parameters of `amos.mergers.MergeKeys` (such as
                "columns", "prefix", or "indicator").

        Returns:
            The roster with the scores.

        """
        table = self.scores(
            source, folder = folder, scores_folder = scores_folder,
            martin_quinn = martin_quinn, update = update)
        by_judge = shapers.is_by_judge(item.data)
        if by_judge:
            item.replace(shapers.ReshapeByAppointment().shape(item.data))
        kwargs.setdefault('on', list(scores._KEYS))
        item = super().apply(item, source = table, **kwargs)
        if by_judge:
            item.replace(shapers.ReshapeByJudge().shape(item.data))
        return item


@dataclasses.dataclass
class AddJcs(_AddScores):
    """Adds each appointment's Judicial Common Space score as "jcs".

    The "source" parameter says where the scores come from:

    | Source | Scores |
    | --- | --- |
    | `computed` (the default) | Computed by the judicial-common-space package from the FJC's files and Voteview's NOMINATE scores: the score of the judge's home-state senators of the president's party, or else of the president, and for a justice, the justice's Martin-Quinn score in the first term of the appointment, put on the same scale. |
    | `published` | The published scores where there are any (Epstein et al.'s for judges of the courts of appeals and justices, and Boyd's for district judges), and the computed ones for the rest. "jcs_source" says which each is. |
    | a file or table | Any table of scores with "nid", "sequence", and "jcs". |

    Wraps:
        `scores.jcs_scores`, and `amos.mergers.MergeKeys`, which matches
        the scores to the appointments.

    """

    """ Required Methods """

    def scores(
        self,
        source: Any,
        *,
        folder: pathlib.Path | str | None = None,
        scores_folder: pathlib.Path | str | None = None,
        martin_quinn: pathlib.Path | str | None = None,
        update: bool = False) -> Any:
        """Returns the Judicial Common Space scores that `source` names.

        Args:
            source: "computed", "published", None (which is "computed"), or
                a file or table of scores.
            folder: the data folder with the FJC's files.
            scores_folder: the folder for the other files.
            martin_quinn: the path of the file of Martin-Quinn scores.
            update: whether to download the files again.

        Returns:
            The table of scores (see `scores.jcs_scores`), or `source` if it
                names a file or table.

        """
        if source is None or (
            isinstance(source, str) and source.lower() in _JCS_SOURCES):
            published = isinstance(source, str) and (
                source.lower() == 'published')
            return scores.jcs_scores(
                folder, scores_folder = scores_folder,
                martin_quinn = martin_quinn, published = published,
                update = update)
        return source


@dataclasses.dataclass
class AddMq(_AddScores):
    """Adds the Martin-Quinn scores of each appointment to the Supreme Court.

    The scores are those of Martin and Quinn (https://mqscores.wustl.edu),
    estimated from the justices' votes in each term. A justice's terms
    belong to the appointment that the justice served in then, so William
    Rehnquist's terms as Chief Justice are those of his second appointment.
    The added columns are "mq_first" and "mq_last" (the justice's score in
    the first and last terms of the appointment), "mq_mean" (their mean),
    and "mq_terms" (the number of terms scored). They are missing for every
    other appointment.

    The "source" parameter can name a file or table of the scores of each
    appointment, with "nid" and "sequence". Without it, the scores are
    downloaded, or read from "martin_quinn" (a "justices.csv" saved from
    https://mqscores.wustl.edu/measures.php in a browser, since the website
    sometimes refuses automated requests).

    Wraps:
        `scores.mq_scores`, and `amos.mergers.MergeKeys`, which matches the
        scores to the appointments.

    """

    """ Required Methods """

    def scores(
        self,
        source: Any,
        *,
        folder: pathlib.Path | str | None = None,
        scores_folder: pathlib.Path | str | None = None,
        martin_quinn: pathlib.Path | str | None = None,
        update: bool = False) -> Any:
        """Returns the Martin-Quinn scores that `source` names.

        Args:
            source: None, or a file or table of scores.
            folder: the data folder with the FJC's files.
            scores_folder: the folder for the file of Martin-Quinn scores.
            martin_quinn: the path of the file of Martin-Quinn scores.
            update: whether to download the files again.

        Returns:
            The table of scores (see `scores.mq_scores`), or `source` if it
                names a file or table.

        Raises:
            RuntimeError: if there is no file of Martin-Quinn scores and it
                cannot be downloaded.

        """
        if source is not None:
            return source
        summary: pd.DataFrame = scores.mq_scores(
            folder, scores_folder = scores_folder,
            martin_quinn = martin_quinn, update = update)
        return summary
