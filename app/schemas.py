from typing import List, Optional

from pydantic import BaseModel, Field


class SkillNode(BaseModel):
    id: str = Field(..., description="Stable node id for a skill or misconception.")
    skill_type: str = Field(..., description="e.g., misconception, mastery, strategy, habit.")
    description: str = Field(..., description="Short description of the node.")
    evidence: Optional[str] = Field(None, description="Evidence from transcript or logic trace.")
    mastery: float = Field(0.0, ge=0.0, le=1.0)
    last_seen_at: int = Field(..., description="Epoch ms when last observed.")
    tags: List[str] = Field(default_factory=list)
    source: str = Field("logic_gap", description="Origin of node: logic_gap|success|mentor_note")


class ManageGeneUpdate(BaseModel):
    prompt_delta: str = Field(..., description="Suggested changes to the tutor system prompt.")
    rationale: str = Field(..., description="Why the change improves learning outcomes.")


class IntentResult(BaseModel):
    label: str
    confidence: float
    pivot_text: Optional[str] = None
