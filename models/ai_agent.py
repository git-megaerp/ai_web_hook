# -*- coding: utf-8 -*-
import base64
from odoo import fields, models, _, api
from odoo.exceptions import UserError


class AIAgentTelephony(models.Model):
    _inherit = "ai.agent"

    # ========== TELEPHONY AI FIELDS ==========
    telephony_ai = fields.Boolean(string="Telephony AI")

    t_livekit_url = fields.Char(string="LiveKit URL")
    t_odoo_chat_url = fields.Char(string="Odoo Chat Webhook URL")
    t_odoo_token = fields.Char(string="Odoo Auth Token")
    t_greeting = fields.Char(string="Greeting Message", default="سلام! من دستیار صوتی Mega ERP هستم.")
    t_username = fields.Char(string="User Name", default="mega_agent")
    t_password = fields.Char(string="Password", default="123456")

    t_livekit_api_secret = fields.Char(
        string="LiveKit API Secret",
        compute="_compute_livekit_secret",
        inverse="_inverse_livekit_secret",
        store=False
    )
    t_voice_type = fields.Selection([
        ('male', "Male"),
        ('female', "Female")
    ], string="Voice Type", default="female")

    t_generated_file = fields.Binary("Generated File")
    t_generated_filename = fields.Char("Filename", default="telephony_agent_config.py")

    @api.depends()
    def _compute_livekit_secret(self):
        """Load value from system settings"""
        Param = self.env['ir.config_parameter'].sudo()
        secret = Param.get_param("ai.mega_token", default="")
        for rec in self:
            rec.t_livekit_api_secret = secret

    def _inverse_livekit_secret(self):
        """Save value back to system settings if user changed it"""
        Param = self.env['ir.config_parameter'].sudo()
        for rec in self:
            if rec.t_livekit_api_secret:
                Param.set_param("ai.mega_token", rec.t_livekit_api_secret)

    def action_generate_telephony_file(self):
        import requests

        for rec in self:
            try:
                url = "http://192.168.13.101:31768/update_config"
                payload = {
                    "livekit_url": rec.t_livekit_url,
                    "livekit_secret": rec.t_livekit_api_secret,
                    "odoo_chat_url": rec.t_odoo_chat_url,
                    "odoo_token": rec.t_odoo_token,
                    "greeting": rec.t_greeting,
                    "voice_type": rec.t_voice_type,
                    "token": rec.t_odoo_token,
                    "username": rec.t_username,
                    "password": rec.t_password

                }
                requests.post(url, json=payload, timeout=5)
            except Exception as e:
                raise UserError(f"خطا در ارسال اطلاعات به سرور 101: {e}")

        return {
            "type": "ir.actions.act_window",
            "res_model": "ai.agent",
            "view_mode": "form",
            "res_id": self.id,
            "target": "current",
        }
