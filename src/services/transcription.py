"""Deepgram transcription service for real-time speech-to-text."""

from typing import Optional, Dict, Any
import asyncio
import json

from deepgram import (
    DeepgramClient,
    DeepgramClientOptions,
    LiveTranscriptionEvents,
    LiveOptions,
)

from src.config import settings
from src.logger import setup_logger

logger = setup_logger(__name__)


class TranscriptionService:
    """
    Real-time speech-to-text transcription using Deepgram API.

    Handles live audio streaming and converts speech to text with
    support for numerical values and named entities.
    """

    def __init__(self) -> None:
        """Initialize the Deepgram client."""
        config = DeepgramClientOptions(
            options={"keepalive": "true"}
        )
        self.deepgram = DeepgramClient(settings.deepgram_api_key, config)
        self.connection = None
        self.is_connected = False

        logger.info("TranscriptionService initialized")

    async def start_live_transcription(
        self,
        on_transcript: callable,
        on_error: Optional[callable] = None
    ) -> None:
        """
        Start live transcription session.

        Args:
            on_transcript: Callback function for transcript events.
            on_error: Optional callback for error events.
        """
        try:
            # Configure live transcription options
            options = LiveOptions(
                model="nova-2",
                language="en-US",
                smart_format=True,
                punctuate=True,
                interim_results=True,
                utterance_end_ms="1000",
                vad_events=True,
            )

            # Create connection
            self.connection = self.deepgram.listen.live.v("1")

            # Register event handlers
            self.connection.on(LiveTranscriptionEvents.Transcript, on_transcript)

            if on_error:
                self.connection.on(LiveTranscriptionEvents.Error, on_error)

            # Start connection
            if await self.connection.start(options):
                self.is_connected = True
                logger.info("Live transcription started successfully")
            else:
                logger.error("Failed to start live transcription")

        except Exception as e:
            logger.error(f"Error starting live transcription: {e}")
            raise

    async def send_audio(self, audio_data: bytes) -> None:
        """
        Send audio data to Deepgram for transcription.

        Args:
            audio_data: Audio bytes to transcribe.
        """
        if not self.is_connected or not self.connection:
            logger.warning("Not connected to Deepgram")
            return

        try:
            self.connection.send(audio_data)
        except Exception as e:
            logger.error(f"Error sending audio data: {e}")

    async def stop_transcription(self) -> None:
        """Stop the live transcription session."""
        if self.connection:
            try:
                await self.connection.finish()
                self.is_connected = False
                logger.info("Live transcription stopped")
            except Exception as e:
                logger.error(f"Error stopping transcription: {e}")

    async def transcribe_file(self, audio_file_path: str) -> Dict[str, Any]:
        """
        Transcribe an audio file (pre-recorded).

        Args:
            audio_file_path: Path to the audio file.

        Returns:
            Transcription result.
        """
        try:
            with open(audio_file_path, "rb") as audio:
                source = {"buffer": audio, "mimetype": "audio/wav"}

                options = {
                    "model": "nova-2",
                    "smart_format": True,
                    "punctuate": True,
                }

                response = self.deepgram.listen.prerecorded.v("1").transcribe_file(
                    source, options
                )

                transcript = response["results"]["channels"][0]["alternatives"][0]["transcript"]

                logger.info(f"File transcription complete: {transcript}")

                return {
                    "success": True,
                    "transcript": transcript,
                    "full_response": response
                }

        except Exception as e:
            logger.error(f"Error transcribing file: {e}")
            return {
                "success": False,
                "error": str(e)
            }


class MockTranscriptionService:
    """
    Mock transcription service for testing without Deepgram API.

    Simulates transcription by returning the input as-is.
    """

    def __init__(self) -> None:
        """Initialize mock service."""
        self.is_connected = False
        logger.info("MockTranscriptionService initialized")

    async def start_live_transcription(
        self,
        on_transcript: callable,
        on_error: Optional[callable] = None
    ) -> None:
        """Mock start of live transcription."""
        self.is_connected = True
        logger.info("Mock live transcription started")

    async def send_audio(self, audio_data: bytes) -> None:
        """Mock audio sending."""
        pass

    async def stop_transcription(self) -> None:
        """Mock stop transcription."""
        self.is_connected = False
        logger.info("Mock transcription stopped")

    async def transcribe_file(self, audio_file_path: str) -> Dict[str, Any]:
        """Mock file transcription."""
        return {
            "success": True,
            "transcript": "Mock transcript",
            "full_response": {}
        }
