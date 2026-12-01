from pydantic import BaseModel
from sqlmodel import Session, select

from backend.question.models import QuestionType
from backend.question.schema import QType
from backend.repository import SQLModelRepository

VALID_QTYPES: dict[QType, str] = {
    QType.MC: "A question where the learner selects one correct option from a set of choices.",
    QType.MCQ: "A multiple choice question with one correct answer among several options.",
    QType.MA: "A question where the learner selects all correct options from a set of choices.",
    QType.TF: "A question where the learner determines whether a statement is true or false.",
    QType.FB: "A question where the learner completes missing text in a prompt.",
    QType.NUM: "A question where the learner provides a numeric answer.",
    QType.PARSONS: "A question where the learner orders or assembles provided blocks.",
    QType.MULTI: "Contains multiple types",
}


class QuestionTypeRepository(SQLModelRepository[QuestionType, BaseModel]):
    def __init__(self, session: Session) -> None:
        super().__init__(session, QuestionType)

    def get_by_name(self, name: QType | str) -> QuestionType | None:
        qtype = name if isinstance(name, QType) else QType(name.lower())
        return self._session.exec(
            select(QuestionType).where(QuestionType.name == qtype)
        ).first()


def seed_question_types(repository: QuestionTypeRepository) -> None:
    """Stage any missing entries in the question type catalog."""
    for qtype, description in VALID_QTYPES.items():
        if repository.get_by_name(qtype) is None:
            repository.add(
                QuestionType(
                    name=qtype,
                    description=description,
                    display_name=qtype.display_name,
                )
            )
