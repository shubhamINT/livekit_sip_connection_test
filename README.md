# LiveKit SIP & Agent Sample

This folder contains a standalone sample for testing LiveKit SIP integration with an AI agent. It demonstrates two different ways to connect SIP calls to LiveKit.

## Contents

- `agent.py`: A LiveKit agent runtime using a `BankingAgent`.
- `server.py`: A FastAPI server with endpoints for token generation and call triggering.
- `exotel_sip_test.py`: **Method 1: Direct SIP INVITE.** A script to send a raw SIP INVITE to a SIP server (like Exotel).
- `outbound_call.py`: **Method 2: LiveKit SIP API.** Logic to trigger calls using LiveKit's SIP Participant API (used by Twilio and registered trunks).
- `agents/banking/`: Folder containing the banking agent logic and prompts.
- `services/lvk_services.py`: Centralized LiveKit API wrappers.
- `api_data_structure/`: Pydantic models for API requests.
- `.env.example`: A template for environment variables.
- `pyproject.toml`: Dependency definition for `uv`.

## Setup

1. **Install `uv`** (if not already installed):
   Follow instructions at [astral.sh/uv](https://astral.sh/uv).

2. **Configure environment**:

   ```bash
   cp .env.example .env
   # Edit .env with your LiveKit, OpenAI, and Cartesia credentials
   ```

3. **Install dependencies and download models**:

   ```bash
   # Sync dependencies
   uv sync

   # Download necessary AI models (Silero VAD, etc.)
   uv run agent.py download-files
   ```

## Running the Sample

### 1. Start the LiveKit Agent

In one terminal:

```bash
uv run agent.py dev
```

### 2. Start the API Server

In another terminal:

```bash
uv run server.py
```

### 3. Trigger a Call

#### Option A: Direct SIP INVITE (Exotel Style)

This bypasses LiveKit's trunk system and sends a raw INVITE.

```bash
# Update details in exotel_sip_test.py, then run:
uv run exotel_sip_test.py
```

Or via the API:

- **POST** to `http://localhost:8000/api/testsip` with the required JSON body.

#### Option B: LiveKit SIP API (Twilio Style)

This uses LiveKit's SIP Participant API. You must have a SIP trunk registered in LiveKit.

```bash
# POST to http://localhost:8000/api/makeCall
# {
#   "phone_number": "+1234567890",
#   "agent_type": "bank",
#   "call_from": "twilio"
# }
```

## Comparisons

- **Exotel/Custom**: Uses `exotel_sip_test.py`. Good for testing specific SIP headers, TCP/UDP transport, and direct peer-to-peer SIP trunking.
- **Twilio/LiveKit API**: Uses `outbound_call.py`. Uses LiveKit's managed SIP infrastructure. Requires registering a trunk first (see `outbound_trunk_twilio.json`).
