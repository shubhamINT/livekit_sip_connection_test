import logging
import os
from dotenv import load_dotenv
from livekit import rtc
from livekit.agents import (
    AgentSession,
    JobContext,
    WorkerOptions,
    cli,
    room_io,
)
from agents.banking.banking_agent import BankingAgent
from livekit.plugins import cartesia
from livekit.plugins.openai import realtime
from openai.types.realtime import AudioTranscription
from openai.types.beta.realtime.session import TurnDetection
import asyncio

logger = logging.getLogger("agent")
load_dotenv(override=True)

async def entrypoint(ctx: JobContext):
    logger.info(f"Agent session starting | room: {ctx.room.name}")

    # For this sample, we always use the BankingAgent
    agent_instance = BankingAgent(room=ctx.room)
    logger.info("Initialized BankingAgent for room")

    llm = realtime.RealtimeModel(
        model="gpt-4o-realtime-preview", # Standard realtime model name
        input_audio_transcription=AudioTranscription(
            model="gpt-4o-mini-transcribe",
        ),
        turn_detection=TurnDetection(
            type="semantic_vad",
            threshold=0.5,
            prefix_padding_ms=300,
            silence_duration_ms=200,
        ),
        api_key=os.getenv("OPENAI_API_KEY"),
    )
    
    tts = cartesia.TTS(
        api_key=os.getenv("CARTESIA_API_KEY"),
        voice=os.getenv("CARTESIA_VOICE_ID", "79a36f69-714a-4c14-a664-9646c2451368"), # Use a default or env
    )
    
    session = AgentSession(
        llm=llm,
        tts=tts,
        preemptive_generation=True,
        use_tts_aligned_transcript=True,
    )

    # Configure room options
    room_options = room_io.RoomOptions(
        audio_input=True,
        audio_output=True,
        close_on_disconnect=True,
    )
    
    await session.start(
        agent=agent_instance,
        room=ctx.room,
        room_options=room_options,
    )

    logger.info("Waiting for participant...")
    participant = await ctx.wait_for_participant()
    logger.info(f"Participant joined: {participant.identity}")

    # Send welcome message
    await session.say(text=agent_instance.welcome_message, allow_interruptions=True)

    # Keep alive until disconnected
    participant_left = asyncio.Event()
    @ctx.room.on("participant_disconnected")
    def on_participant_disconnected(p: rtc.RemoteParticipant):
        if p.identity == participant.identity:
            participant_left.set()

    while ctx.room.connection_state == rtc.ConnectionState.CONN_CONNECTED and not participant_left.is_set():
        await asyncio.sleep(1)

    await session.aclose()
    await llm.aclose()
    await tts.aclose()

if __name__ == "__main__":
    cli.run_app(
        WorkerOptions(
            entrypoint_fnc=entrypoint,
            agent_name="sample_banking_agent",
        )
    )
