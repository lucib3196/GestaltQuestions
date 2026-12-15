from dataclasses import dataclass

from backend.accounts.model import User
from backend.developer.model import DeveloperProfile
from backend.question.models import Question


@dataclass(frozen=True)
class DeveloperActor:
    """Pair a test user with its developer profile."""

    user: User
    profile: DeveloperProfile


@dataclass(frozen=True)
class DeveloperWithQuestion(DeveloperActor):
    """Include a question owned by the developer actor."""

    question: Question
