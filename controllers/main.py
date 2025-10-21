from odoo import http, SUPERUSER_ID
from odoo.http import request, Response
import json
import logging
import threading
import time

_logger = logging.getLogger(__name__)

SECRET_TOKEN = "test"
DEFAULT_AGENT_NAME = "test"
ACTIVE_REQUESTS = {}
LOCK = threading.Lock()


class AIWebhookMinimal(http.Controller):

    def _extract_token(self):
        auth = request.httprequest.headers.get("Authorization")
        if auth and auth.lower().startswith("bearer "):
            return auth.split(" ", 1)[1].strip()
        return request.httprequest.headers.get("X-Webhook-Token")

    @http.route("/ai/webhook", type="http", auth="none", methods=["POST"], csrf=False)
    def ai_webhook(self, **post):
        try:
            token = self._extract_token()
            if not token or token != SECRET_TOKEN:
                return Response(status=204)

            try:
                payload = json.loads(request.httprequest.data.decode("utf-8"))
            except Exception:
                payload = {}

            prompt = payload.get("prompt") or payload.get("message") or ""
            phone_number = payload.get("phone") or payload.get("mobile")
            agent_name = payload.get("agent_name", DEFAULT_AGENT_NAME)
            channel = payload.get("channel") 

            if not prompt:
                return Response(status=204)

            request_id = f"{time.time()}_{threading.get_ident()}"

            with LOCK:
                ACTIVE_REQUESTS[agent_name] = request_id

            time.sleep(0.05)
            with LOCK:
                if ACTIVE_REQUESTS.get(agent_name) != request_id:
                    _logger.info(f"🔸 Ignored early request for {agent_name}")
                    return Response(status=204)

            admin_user = request.env['res.users'].sudo().search([('login', '=', 'admin')], limit=1)
            env = request.env(user=admin_user.id if admin_user else SUPERUSER_ID)
            ai_agent = env["ai.agent"].sudo().search([("name", "=", agent_name)], limit=1)

            if not ai_agent:
                return Response(status=204)

            context_data = {}
            if phone_number:
                context_data["phone"] = phone_number
            if channel:
                context_data["channel"] = channel  

            try:
                if phone_number:
                    prompt = f"[Phone: {phone_number}]\n{prompt}"
                if channel:
                    prompt = f"[Channel: {channel}]\n{prompt}"  

                result = ai_agent.get_direct_response(prompt=prompt)                
                reply = result[0] if isinstance(result, (list, tuple)) and result else str(result or "")
            except Exception as e:
                _logger.exception("AI response failed: %s", e)
                return Response(status=204)

            with LOCK:
                if ACTIVE_REQUESTS.get(agent_name) != request_id:
                    _logger.info(f"⚪ Finished late -> ignored ({agent_name})")
                    return Response(status=204)

            return Response(
                json.dumps({"ok": True, "reply": reply, "agent": agent_name}, ensure_ascii=False),
                content_type="application/json; charset=utf-8",
            )

        except Exception as e:
            _logger.exception("AI Webhook crashed: %s", e)
            return Response(status=204)
