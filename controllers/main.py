from odoo import http
from odoo.http import request, Response
import json
import logging

_logger = logging.getLogger(__name__)

SECRET_TOKEN = "test"
DEFAULT_AGENT_NAME = "test"

class AIWebhookMinimal(http.Controller):

    def _extract_token(self):
        auth = request.httprequest.headers.get("Authorization")
        if auth and auth.lower().startswith("bearer "):
            return auth.split(" ", 1)[1].strip()
        return request.httprequest.headers.get("X-Webhook-Token")

    @http.route("/ai/webhook", type="http", auth="none", methods=["POST"], csrf=False)
    def ai_webhook(self, **post):
        try:
            # --- 1) Token Check ---
            token = self._extract_token()
            if not token or token != SECRET_TOKEN:
                _logger.warning("Unauthorized webhook access from %s", request.httprequest.remote_addr)
                return Response(json.dumps({"error": "unauthorized"}), status=401, content_type="application/json")

            # --- 2) Parse JSON manually ---
            raw_body = request.httprequest.data
            try:
                payload = json.loads(raw_body.decode("utf-8"))
            except Exception:
                payload = {}

            _logger.info("Webhook raw body: %s", raw_body)
            _logger.info("Webhook parsed payload: %s", payload)

            prompt = payload.get("prompt") or payload.get("message") or ""
            agent_name = payload.get("agent_name", DEFAULT_AGENT_NAME)

            if not prompt:
                return Response(json.dumps({"error": "empty_prompt"}), content_type="application/json")

            # --- 3) Force run as admin user ---
            admin_user = request.env['res.users'].sudo().search([('login', '=', 'admin')], limit=1)
            env = request.env(user=admin_user.id) if admin_user else request.env.sudo()
            ai_agent = env["ai.agent"].sudo().search([("name", "=", agent_name)], limit=1)

            if not ai_agent:
                return Response(json.dumps({"error": "agent_not_found", "agent_name": agent_name}),
                                content_type="application/json")

            # --- 4) Execute AI agent safely ---
            try:
                result = ai_agent.get_direct_response(prompt=prompt)
                if isinstance(result, (list, tuple)):
                    reply = result[0] if result else ""
                else:
                    reply = str(result) if result else ""
            except Exception as e:
                _logger.exception("AI response failed: %s", e)
                return Response(json.dumps({"error": "ai_error", "message": str(e)}),
                                content_type="application/json")

            return Response(
                json.dumps({"ok": True, "reply": reply, "agent": agent_name}, ensure_ascii=False),
                content_type="application/json; charset=utf-8"
            )


        except Exception as e:
            _logger.exception("AI Webhook crashed: %s", e)
            return Response(json.dumps({"error": "server_error", "message": str(e)}),
                            status=500, content_type="application/json")
