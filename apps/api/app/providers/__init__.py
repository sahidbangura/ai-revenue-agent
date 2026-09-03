"""External provider interfaces and mock implementations."""

from app.providers.ai import AiProvider, AiRequest, AiResponse, MockAiProvider, get_ai_provider
from app.providers.calendar import CalendarProvider, MockCalendarProvider, get_calendar_provider
from app.providers.job_queue import JobQueue, MockJobQueue, get_job_queue
from app.providers.sms import MockSmsProvider, OutboundSms, SmsProvider, get_sms_provider
from app.providers.storage import (
    MockObjectStorageProvider,
    ObjectStorageProvider,
    get_object_storage_provider,
)

__all__ = [
    "AiProvider",
    "AiRequest",
    "AiResponse",
    "CalendarProvider",
    "JobQueue",
    "MockAiProvider",
    "MockCalendarProvider",
    "MockJobQueue",
    "MockObjectStorageProvider",
    "MockSmsProvider",
    "ObjectStorageProvider",
    "OutboundSms",
    "SmsProvider",
    "get_ai_provider",
    "get_calendar_provider",
    "get_job_queue",
    "get_object_storage_provider",
    "get_sms_provider",
]
