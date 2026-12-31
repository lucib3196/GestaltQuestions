"""Assemble the owner-facing question access response."""

from collections import defaultdict
from collections.abc import Collection
from uuid import UUID

from sqlmodel import Session

from backend.developer.model import DeveloperProfile
from backend.question.queries.access_breakdown import (
    get_account_grant,
    get_eligible_collection_paths,
    get_visible_recipients,
)
from backend.question.resolvers.access_breakdown import (
    CollectionAccessPath,
    QuestionAccessBreakdown,
    preview_access_change,
)
from backend.question.resolvers.collection_access import CollectionInheritancePolicy
from backend.question.resolvers.question_access import select_strongest_access
from backend.resources import AccessLevel, Resource, ResourceStatus, ResourceType
from backend.resources.access.authorizer import ACCESS_RANK
from backend.resources.exceptions import ResourceAccessDenied, ResourceNotFound
from backend.resources.repository import ResourceRepository
from backend.resources.types import Actor
from pydantic import BaseModel, Field
from typing import Literal

from .schemas import QuestionAccessRead
from .queries import get_direct_grants






class QuestionAccessBreakdownService[ActorT:Actor]:
    """Explain all visible collaborators in a single read snapshot."""
    
    def __init__(self, session: Session)->None:
        self._session = session
        
        
    def get_breakdown(self, actor: ActorT, question_id: UUID)->QuestionAccessRead: