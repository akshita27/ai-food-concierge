# 🍔 WhatsApp Food Bot — Swiggy × Zomato × Claude

A WhatsApp chatbot that compares food prices across **Swiggy** and **Zomato** in real time using their MCP servers, then places your order on the cheaper platform — all via a WhatsApp conversation.

---

## Architecture

```
You (WhatsApp)
      │
      ▼
Twilio WhatsApp API
      │  POST /webhook
      ▼
FastAPI Server  (Python)
      │
      ▼
Claude claude-sonnet-4-20250514  ◄──── System prompt + conversation history
      │
      │  tool_use (parallel)
      ├──────────────────────────────────────────────┐
      ▼                                              ▼
Swiggy MCP Server (SSE)               Zomato MCP Server (SSE)
  search_restaurants                    search_restaurants
  get_menu                              get_menu
  place_order                           place_order
  track_order                           track_order
  ...                                   ...
```

**How it works:**
1. You send a WhatsApp message: _"Order 2 Margherita pizzas near Koramangala"_
2. FastAPI receives the Twilio webhook and loads your conversation state
3. Claude decides to call `swiggy__search_restaurants` AND `zomato__search_restaurants` in parallel
4. Both MCP servers return results; Claude compares prices, delivery time, ratings
5. Claude replies: _"Zomato's Domino's is ₹50 cheaper and 7 min faster. Shall I order?"_
6. You reply _"Yes"_ → Claude calls `zomato__place_order` → done ✅

---

## Project Structure

```
whatsapp-food-bot/
├── main.py                  # FastAPI app entry point
├── requirements.txt
├── .env.example             # Copy to .env and fill in
│
└── app/
    ├── config.py            # Pydantic settings (reads .env)
    ├── conversation.py      # Per-user conversation state & history
    ├── agent.py             # Claude agentic loop (tool call orchestration)
    │
    ├── mcp/
    │   ├── __init__.py
    │   └── client.py        # MCP SSE client for Swiggy & Zomato
    │
    └── routes/
        ├── __init__.py
        └── webhook.py       # POST /webhook  (Twilio handler)
                             # GET  /health
```

---

## Setup

### 1. Clone & install dependencies

```bash
git clone <your-repo>
cd whatsapp-food-bot
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env`:

| Variable | Where to get it |
|---|---|
| `ANTHROPIC_API_KEY` | [console.anthropic.com](https://console.anthropic.com) |
| `TWILIO_ACCOUNT_SID` | Twilio Console → Account Info |
| `TWILIO_AUTH_TOKEN` | Twilio Console → Account Info |
| `TWILIO_WHATSAPP_NUMBER` | Twilio Console → Messaging → Senders (Sandbox: `whatsapp:+14155238886`) |
| `SWIGGY_MCP_SERVER_URL` | Your Swiggy MCP SSE endpoint |
| `ZOMATO_MCP_SERVER_URL` | Your Zomato MCP SSE endpoint |
| `SWIGGY_MCP_API_KEY` | If auth required on Swiggy MCP |
| `ZOMATO_MCP_API_KEY` | If auth required on Zomato MCP |

### 3. Run the server

```bash
python main.py
# or
uvicorn main:app --reload --port 8000
```

### 4. Expose to the internet (Twilio needs a public URL)

```bash
# Option A — ngrok (for dev)
ngrok http 8000
# Copy the https://xxxx.ngrok.io URL

# Option B — deploy to Railway / Render / EC2 / etc.
```

### 5. Configure Twilio webhook

1. Go to [Twilio Console](https://console.twilio.com) → **Messaging** → **Sandbox** (or your number)
2. Set **"When a message comes in"** to:
   ```
   https://your-public-url.com/webhook
   ```
   Method: `HTTP POST`
3. Save.

### 6. Test on WhatsApp

Send a message to your Twilio sandbox number:
```
Order 2 Margherita pizzas near Koramangala, Bangalore
```

---

## Conversation Commands

| Command | Effect |
|---|---|
| Any food order request | Searches both platforms and compares |
| `yes` / `ok` / `go ahead` | Confirms and places the pending order |
| `reset` / `cancel` / `new order` | Clears conversation and starts fresh |
| `track` | Asks Claude to track your latest order |

---

## Example Conversation

```
You:   Order butter chicken from a good place near HSR Layout

Bot:   Found these options for Butter Chicken (1 portion):

       🟠 Swiggy — Punjabi Dhaba
           ₹320 + ₹25 delivery | ⏱ 40 min | ⭐ 4.3

       🔴 Zomato — Moti Mahal
           ₹299 + ₹0 delivery | ⏱ 35 min | ⭐ 4.5

       👉 Zomato wins — ₹46 cheaper and faster.
       Shall I order Butter Chicken from Moti Mahal on Zomato? (Total: ₹299)

You:   Yes

Bot:   ✅ Order placed on Zomato!
       Order ID: ZM-8472910
       Estimated delivery: 35 min (by 7:45 PM)
       Track your order in the Zomato app.
```

---

## MCP Tool Naming Convention

To disambiguate tools from two platforms, all tool names are prefixed:

```
swiggy__search_restaurants    →  calls 'search_restaurants' on Swiggy MCP
zomato__place_order           →  calls 'place_order' on Zomato MCP
```

Claude automatically routes each tool call to the correct MCP server.

---

## Customisation

### Add a new platform (e.g. Blinkit)
1. Add `BLINKIT_MCP_SERVER_URL` to `config.py` and `.env`
2. In `mcp/client.py`, add Blinkit to `get_all_tools()` and the routing in `call_tool()`
3. Update the system prompt in `agent.py`

### Persist conversations across restarts
Replace `ConversationStore` in `conversation.py` with a Redis-backed store using `redis-py`.

### Add user authentication
Add a step where the bot asks for a PIN or OTP before placing orders.

---

## Deployment (Production)

```bash
# Dockerfile snippet
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

Recommended: **Railway**, **Render**, or **Google Cloud Run** for easy HTTPS + auto-scaling.

---

## License
MIT
