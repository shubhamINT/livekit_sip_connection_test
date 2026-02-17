import os
import logging
import uuid
from typing import Literal
from google.protobuf.json_format import MessageToDict
from services.lvk_services import (
    create_room,
    create_agent_dispatch,
    create_sip_participant,
    format_success_response,
    format_error_response
)

class OutboundCall:
    def __init__(self):
        self.twilio_trunk_id = os.getenv("SIP_OUTBOUND_TRUNK_ID_TWILIO")
        self.logger = logging.getLogger("outbound-call")

    async def make_call(self, phone_number: str, 
                         agent_type: str = "bank", 
                         call_from: Literal["exotel", "twilio"] = "twilio"):
        """
        Standard LiveKit SIP API approach (used for Twilio or registered Exotel trunks).
        """
        try:
            unique_room_name = f"outbound-{phone_number[-4:]}-{uuid.uuid4().hex[:6]}"
            
            # 1. Create room
            await create_room(
                room_name=unique_room_name,
                agent=agent_type,
                empty_timeout=60,
                max_participants=3
            )
            
            # 2. Create agent dispatch
            dispatch = await create_agent_dispatch(
                room=unique_room_name,
                agent_name="sample_banking_agent" # Matches agent_name in agent.py
            )

            # 3. Create SIP participant (The dial-out part)
            trunk_id = self.twilio_trunk_id
            
            sip_participant = await create_sip_participant(
                room_name=unique_room_name,
                trunk_id=trunk_id,
                call_to=phone_number,
                identity=phone_number
            )

            return format_success_response(
                message="SIP participant request created (SIP API)",
                data={
                    "room": unique_room_name,
                    "participant": MessageToDict(sip_participant),
                    "dispatch": MessageToDict(dispatch),
                    "trunk_id": trunk_id,
                    "call_from": call_from,
                    "call_to": phone_number
                }
            )

        except Exception as e:
            self.logger.error(f"Error making outbound call: {e}")
            return format_error_response(message="Error making outbound call", error=e)
