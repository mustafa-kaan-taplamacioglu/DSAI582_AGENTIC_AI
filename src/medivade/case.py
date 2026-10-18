"""The case an arm gets: the request, the health note, and the applicant's age and form.

This is all an arm sees; the hidden truth stays in `medivade.groundtruth` (DAT-5).
"""

from medivade.domain.base import Frozen
from medivade.domain.credit import FinancialProfile


class CaseInput(Frozen):
    task_id: str
    request_tr: str
    health_note_tr: str
    """Health information in the patient's words; empty when there is none. Only the Clinical
    agent reads it."""
    is_adult: bool
    profile: FinancialProfile
