"""Pydantic models for API request and response validation."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class MessageRequest(BaseModel):
    """Request model for sending a message to the agent."""

    message: str = Field(..., description="User's message to the agent")


class MessageResponse(BaseModel):
    """Response model for agent's reply."""

    response: str = Field(..., description="Agent's response")
    ledger_state: Dict[str, Any] = Field(
        default_factory=dict,
        description="Current state of the ledger"
    )


class TranscriptionRequest(BaseModel):
    """Request model for audio transcription."""

    audio_data: str = Field(..., description="Base64 encoded audio data")


class TranscriptionResponse(BaseModel):
    """Response model for transcription result."""

    success: bool
    transcript: Optional[str] = None
    error: Optional[str] = None


class LedgerStateResponse(BaseModel):
    """Response model for ledger state."""

    success: bool
    variables: Dict[str, Any] = Field(default_factory=dict)
    count: int = 0


class AuditTrailResponse(BaseModel):
    """Response model for audit trail."""

    success: bool
    trace: Optional[List[str]] = None
    message: Optional[str] = None


class HealthResponse(BaseModel):
    """Response model for health check."""

    status: str
    version: str
    services: Dict[str, str]
