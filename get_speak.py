"""
GET-based Text-to-Speech Trigger.

يضيف نقطة نهاية (endpoint) تستقبل نصاً عبر طلب GET من خلال متغير في رابط
الويب (query parameter)، ثم تقوم ببث أمر "speak" إلى كل المتصفحات المتصلة
حالياً بالصفحة الرئيسية (index.html)، فيقوم النظام بنطق هذا النص بصوت
مسموع في تلك الصفحة (باستخدام نفس آلية Gemini Live الصوتية المستخدمة أصلاً
في /admin/speak، لكن هنا عبر GET بدلاً من POST حتى يمكن استدعاؤها مباشرة
من رابط في المتصفح أو من أي نظام خارجي بسهولة).

مثال على الاستخدام:
    GET /speak?text=مرحباً بكم
    GET /{tenant_id}/speak?text=مرحباً بكم   (لعميل/فرع محدد)
"""

from __future__ import annotations

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel


class GetSpeakResponse(BaseModel):
    """نموذج الاستجابة الخاص بنقطة نهاية النطق عبر GET."""

    status: str = "ok"
    message: str


def register_get_speak_routes(app: FastAPI, connection_manager, tenant_manager) -> None:
    """تسجيل نقاط نهاية GET الخاصة بتحويل النص إلى صوت في التطبيق الرئيسي.

    تُستدعى هذه الدالة مرة واحدة من main.py بعد إنشاء `app` و
    `connection_manager` و `tenant_manager`.
    """

    @app.get("/speak", response_model=GetSpeakResponse)
    async def speak_via_get(
        text: str = Query(
            ...,
            min_length=1,
            max_length=1000,
            description="النص المراد تحويله إلى صوت في الصفحة الرئيسية",
        )
    ) -> GetSpeakResponse:
        """يستقبل نصاً عبر GET ويجعل كل الصفحات الرئيسية المتصلة تنطقه صوتياً."""
        await connection_manager.broadcast({"type": "speak", "text": text})
        return GetSpeakResponse(
            message=f"تم إرسال أمر النطق إلى {connection_manager.connection_count} عميل متصل"
        )

    @app.get("/{tenant_id}/speak", response_model=GetSpeakResponse)
    async def tenant_speak_via_get(
        tenant_id: str,
        text: str = Query(
            ...,
            min_length=1,
            max_length=1000,
            description="النص المراد تحويله إلى صوت في الصفحة الرئيسية",
        ),
    ) -> GetSpeakResponse:
        """نفس الوظيفة أعلاه، لكن لعميل (tenant) محدد فقط."""
        if not tenant_manager.is_valid_tenant(tenant_id):
            raise HTTPException(status_code=404, detail=f"Tenant not found: {tenant_id}")

        tenant = tenant_manager.get_tenant(tenant_id)
        await tenant.broadcast({"type": "speak", "text": text})
        return GetSpeakResponse(
            message=f"تم إرسال أمر النطق إلى {tenant.connection_count} عميل متصل"
        )
