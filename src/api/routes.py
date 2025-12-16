"""API routes for the Voice Calculator Agent."""

from typing import Dict, Any
from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
import base64

from src.agent.langgraph_agent import LangGraphAgent
from src.services.transcription import TranscriptionService, MockTranscriptionService
from src.api.models import (
    MessageRequest,
    MessageResponse,
    TranscriptionRequest,
    TranscriptionResponse,
    LedgerStateResponse,
    AuditTrailResponse,
    HealthResponse,
)
from src.logger import setup_logger
from src import __version__

logger = setup_logger(__name__)

# Create router
router = APIRouter()

# Global agent instance (in production, use session management)
# Using LangGraph with OpenAI primary and Gemini fallback
agent = LangGraphAgent()
transcription_service = None

try:
    transcription_service = TranscriptionService()
except Exception as e:
    logger.warning(f"Failed to initialize Deepgram service: {e}. Using mock service.")
    transcription_service = MockTranscriptionService()


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """
    Health check endpoint.

    Returns:
        Health status of the service.
    """
    return HealthResponse(
        status="healthy",
        version=__version__,
        services={
            "agent": "operational",
            "transcription": "operational" if transcription_service else "unavailable"
        }
    )


@router.post("/message", response_model=MessageResponse)
async def send_message(request: MessageRequest) -> MessageResponse:
    """
    Send a text message to the agent.

    Args:
        request: Message request containing user's message.

    Returns:
        Agent's response and current ledger state.
    """
    try:
        logger.info(f"Received message: {request.message}")

        # Process message through agent
        response = agent.process_message(request.message)

        # Get current ledger state
        ledger_state = agent.get_ledger_state()

        return MessageResponse(
            response=response,
            ledger_state=ledger_state
        )

    except Exception as e:
        logger.error(f"Error processing message: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/transcribe", response_model=TranscriptionResponse)
async def transcribe_audio(request: TranscriptionRequest) -> TranscriptionResponse:
    """
    Transcribe audio data to text.

    Args:
        request: Transcription request with base64 encoded audio.

    Returns:
        Transcription result.
    """
    try:
        # Decode base64 audio data
        audio_bytes = base64.b64decode(request.audio_data)

        # Save to temporary file and transcribe
        import tempfile
        import os

        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as temp_audio:
            temp_audio.write(audio_bytes)
            temp_path = temp_audio.name

        try:
            result = await transcription_service.transcribe_file(temp_path)
            return TranscriptionResponse(**result)
        finally:
            os.unlink(temp_path)

    except Exception as e:
        logger.error(f"Error transcribing audio: {e}")
        return TranscriptionResponse(success=False, error=str(e))


@router.get("/ledger", response_model=LedgerStateResponse)
async def get_ledger() -> LedgerStateResponse:
    """
    Get the current state of the ledger.

    Returns:
        Current ledger state with all variables.
    """
    try:
        ledger_state = agent.get_ledger_state()
        return LedgerStateResponse(**ledger_state)

    except Exception as e:
        logger.error(f"Error getting ledger state: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ledger/clear")
async def clear_ledger() -> Dict[str, Any]:
    """
    Clear all variables from the ledger.

    Returns:
        Confirmation of ledger clearing.
    """
    try:
        agent.ledger.clear_ledger()
        return {"success": True, "message": "Ledger cleared successfully"}

    except Exception as e:
        logger.error(f"Error clearing ledger: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/audit", response_model=AuditTrailResponse)
async def get_audit_trail() -> AuditTrailResponse:
    """
    Get the audit trail for the last calculation.

    Returns:
        Audit trail with step-by-step breakdown.
    """
    try:
        trail = agent.audit.get_last_calculation_trace()

        if trail["success"]:
            return AuditTrailResponse(
                success=True,
                trace=trail.get("trace", [])
            )
        else:
            return AuditTrailResponse(
                success=False,
                message=trail.get("message", "No audit trail available")
            )

    except Exception as e:
        logger.error(f"Error getting audit trail: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/session/reset")
async def reset_session() -> Dict[str, Any]:
    """
    Reset the current session, clearing all state.

    Returns:
        Confirmation of session reset.
    """
    try:
        agent.reset_session()
        return {"success": True, "message": "Session reset successfully"}

    except Exception as e:
        logger.error(f"Error resetting session: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.websocket("/ws/transcribe")
async def websocket_transcribe(websocket: WebSocket) -> None:
    """
    WebSocket endpoint for real-time audio transcription.

    Accepts audio stream and returns transcriptions in real-time.
    """
    await websocket.accept()
    logger.info("WebSocket connection established")

    try:
        # Callback for transcription events
        async def on_transcript(self, result, **kwargs):
            transcript = result.channel.alternatives[0].transcript
            if transcript:
                await websocket.send_json({
                    "type": "transcript",
                    "text": transcript,
                    "is_final": result.is_final
                })

        # Callback for errors
        async def on_error(self, error, **kwargs):
            logger.error(f"Transcription error: {error}")
            await websocket.send_json({
                "type": "error",
                "error": str(error)
            })

        # Start live transcription
        await transcription_service.start_live_transcription(
            on_transcript=on_transcript,
            on_error=on_error
        )

        # Listen for audio data
        while True:
            data = await websocket.receive_bytes()
            await transcription_service.send_audio(data)

    except WebSocketDisconnect:
        logger.info("WebSocket disconnected")
        await transcription_service.stop_transcription()

    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        await websocket.close()
