# 🤖 MegaERP AI Webhook for Odoo 19

> Secure and minimal webhook endpoint to connect external AI assistants and telephony systems (LiveKit, SIP, or Gemini) directly with **Odoo AI Agents**.

---

## 🧩 Overview

The **MegaERP AI Webhook** module provides a lightweight and secure HTTP endpoint (`/ai/webhook`) for integrating **external AI systems** (e.g., LiveKit Agents, Google Gemini, OpenAI, or custom assistants) with Odoo’s internal **AI Agent** model (`ai.agent`).

It enables real-time message exchange — such as phone call prompts, chat content, or support messages — and returns structured AI-generated responses directly from Odoo’s internal agent logic.

---

## ⚙️ Features

- 🔐 Secure endpoint with **Bearer Token** or `X-Webhook-Token` header  
- ⚡ Lightweight, thread-safe processing using `threading.Lock`  
- 🧠 Executes AI logic via `ai.agent.get_direct_response()`  
- ☎️ Supports external telephony or chat input (`phone`, `channel`)  
- 🧾 Returns clean JSON-formatted responses ready for speech synthesis  
- 🛡️ Debouncing logic to prevent overlapping agent responses  
- 🧩 Designed for LiveKit / SIP / TTS–STT integrated workflows  

---

## 🧠 How It Works

1. **External system (e.g., SIP call, chatbot, or Gemini)** sends a POST request to:
   ```
   /ai/webhook
   ```
2. The module verifies the secret token.
3. Extracts message context (`prompt`, `phone`, `channel`, `agent_name`).
4. Calls the Odoo model:
   ```python
   ai_agent.get_direct_response(prompt=prompt)
   ```
5. Returns a structured JSON with the AI reply:
   ```json
   {
     "ok": true,
     "reply": "در حال انتقال به بخش حسابداری هستم...",
     "agent": "MegaERP Assistant"
   }
   ```

---

## 🧱 Architecture

```
External AI / Voice System ─▶ /ai/webhook ─▶ ai.agent.get_direct_response()
                                     │
                                     └──→ Odoo AI pipeline
```

The design isolates Odoo’s internal logic from external requests — secure, stateless, and high-performance.

---

## 🔐 Security

### Authorization Methods

The module supports two authentication headers:

| Header | Example | Description |
|--------|----------|-------------|
| `Authorization` | `Bearer test` | Preferred |
| `X-Webhook-Token` | `test` | Alternative for low-level clients |

The token is validated against:
```python
SECRET_TOKEN = "test"
```
> ⚠️ **Important:** Change this token in production to a secure random string.

---

## 📦 Files and Structure

| File | Purpose |
|------|----------|
| `main.py` | Core controller handling the `/ai/webhook` endpoint |
| `__manifest__.py` | Module definition and metadata |

---

## 🧰 Controller: `AIWebhookMinimal`

Located in **`main.py`**, defines one endpoint `/ai/webhook` and a few helper utilities.

### Key Methods

| Method | Purpose |
|---------|----------|
| `_extract_token()` | Extracts `Authorization` or `X-Webhook-Token` header |
| `ai_webhook()` | Main webhook endpoint: validates, processes, and responds |

### Endpoint: `/ai/webhook`

| Type | Auth | Method | Response |
|------|-------|---------|-----------|
| HTTP | none | POST | JSON |

#### Example Request
```bash
curl -X POST http://localhost:8069/ai/webhook \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer test" \
  -d '{
        "agent_name": "MegaERP Assistant",
        "phone": "+989309824455",
        "prompt": "می‌خوام با بخش فروش صحبت کنم"
      }'
```

#### Example Response
```json
{
  "ok": true,
  "reply": "در حال انتقال به بخش فروش هستم تا همکاران راهنماییتون کنن.",
  "agent": "MegaERP Assistant"
}
```

---

## 🧠 Thread-Safety and Debouncing

To prevent overlapping or duplicated responses in multi-threaded requests (e.g., rapid STT updates during a call), the module uses:

```python
LOCK = threading.Lock()
ACTIVE_REQUESTS[agent_name] = request_id
```

Each incoming request gets a unique ID (`time + thread ID`) and is processed only if it’s the latest active request for that agent.

Older requests are gracefully ignored with logs like:
```
🔸 Ignored early request for test
⚪ Finished late -> ignored (test)
```

---

## 📡 Integration Use Cases

| Integration | Purpose |
|--------------|----------|
| **LiveKit Agents** | Real-time SIP + AI response loop |
| **Google Gemini** | External LLM-based agent connecting to Odoo logic |
| **PJSUA2 / Asterisk** | Telephony system invoking AI prompts via webhook |
| **Chatbot** | Messenger or web chat interface using Odoo AI backend |
| **TTS/STT Service** | Conversational AI pipeline feeding prompt→reply loop |

---

## 🧾 Return Schema

All responses follow a consistent schema:
```json
{
  "ok": true,
  "reply": "<model-generated string>",
  "agent": "<ai.agent name>"
}
```

On error or token mismatch, the webhook returns:
```json
{}
```
with **HTTP 204 (No Content)** status.

---

## ⚙️ Installation

1. Place module folder in `addons/`:
   ```
   addons/megaerp_ai_webhook/
   ```
2. Update the Odoo app list:
   ```bash
   ./odoo-bin -u base -d your_database
   ```
3. Install the app **MegaERP AI Webhook**.
4. Set your secret token:
   ```python
   SECRET_TOKEN = "secure-random-token"
   ```
5. Restart Odoo service.

---

## 🧩 Manifest Summary

```python
{
    'name': 'MegaERP AI Webhook',
    'version': '19.0.0.1',
    'summary': 'Secure webhook endpoint for external AI agents.',
    'author': 'MegaERP Team',
    'website': 'https://megaerp.ir',
    'depends': ['mail', 'ai'],
    'installable': True,
    'license': 'LGPL-3',
}
```

---

## 🧾 License

Licensed under **LGPL-3 + MegaERP Branding Clause**

- You may modify and redistribute within MegaERP environments.  
- The **MegaERP** name must remain visible in derived works.

---

**Author:** MegaERP Team  
**Website:** [https://megaerp.ir](https://megaerp.ir)  
**Contact:** support@megaerp.ir
