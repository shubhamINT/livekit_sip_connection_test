import os
import uuid
import logging
import json
from typing import Optional 
from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from livekit.api import AccessToken, VideoGrants
from api_data_structure.structure import OutboundCallRequest, SIPTestRequest
from outbound_call import OutboundCall
from services.lvk_services import create_room, create_agent_dispatch
from exotel_sip_test import make_exotel_call
import asyncio

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Sample LiveKit SIP Server")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

outbound_call_svc = OutboundCall()

@app.get("/api/getToken", response_class=PlainTextResponse)
async def get_token(name: str = Query("guest"), room: Optional[str] = Query(None)):
    if not room:
        room = f"sample-room-{uuid.uuid4().hex[:8]}"
        # Pre-create room and dispatch
        await create_room(room_name=room, agent="bank")
        await create_agent_dispatch(room=room, agent_name="sample_banking_agent")

    try:
        token = (
            AccessToken(os.getenv("LIVEKIT_API_KEY"), os.getenv("LIVEKIT_API_SECRET"))
            .with_identity(name)
            .with_name(name)
            .with_grants(VideoGrants(room_join=True, room=room))
        )
        return token.to_jwt()
    except Exception as e:
        logger.error(f"Error generating JWT: {e}")
        return "Error generating token."

@app.post("/api/makeCall")
async def trigger_outbound_call(data: OutboundCallRequest):
    try:
        # Uses LiveKit SIP API (The "Twilio" style approach)
        return await outbound_call_svc.make_call(data.phone_number, data.agent_type, data.call_from)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/testsip")
async def trigger_sip_test_call(data: SIPTestRequest):
    """
    Direct SIP INVITE approach (The "Exotel" style custom approach)
    """
    try:
        res = await asyncio.to_thread(
            make_exotel_call,
            exotel_ip=data.exotel_ip,
            exotel_port=data.exotel_port,
            customer_ip=data.customer_ip,
            customer_port=data.customer_port,
            media_ip=data.media_ip,
            rtp_port=data.rtp_port,
            caller=data.caller,
            callee=data.callee
        )
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
