from enum import StrEnum


class AppointmentStatus(StrEnum):
    SCHEDULED = "scheduled"
    CONFIRMED = "confirmed"
    RESCHEDULE_REQUESTED = "reschedule_requested"
    CANCELLED = "cancelled"
    CALLBACK_REQUESTED = "callback_requested"


class CallStatus(StrEnum):
    QUEUED = "queued"
    INITIATED = "initiated"
    IN_PROGRESS = "in_progress"
    ENDED = "ended"
    FAILED = "failed"


ALLOWED_APPOINTMENT_TRANSITIONS = {
    AppointmentStatus.SCHEDULED: {AppointmentStatus.CONFIRMED, AppointmentStatus.RESCHEDULE_REQUESTED, AppointmentStatus.CANCELLED, AppointmentStatus.CALLBACK_REQUESTED},
    AppointmentStatus.CONFIRMED: {AppointmentStatus.CANCELLED, AppointmentStatus.CALLBACK_REQUESTED},
    AppointmentStatus.RESCHEDULE_REQUESTED: {AppointmentStatus.CONFIRMED, AppointmentStatus.CANCELLED, AppointmentStatus.CALLBACK_REQUESTED},
    AppointmentStatus.CANCELLED: set(),
    AppointmentStatus.CALLBACK_REQUESTED: {AppointmentStatus.CONFIRMED, AppointmentStatus.CANCELLED},
}
