"""Local persistence test only. Neither session uses the application engine."""

from datetime import datetime, timedelta, timezone
from uuid import UUID
from sqlalchemy import create_engine, event, inspect
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from fastapi import HTTPException
from app.services import otp
from app.db.models import OtpChallenge, OtpStatus, OtpPurpose, User


def check_refresh():
    engine = create_engine(
        "sqlite://",
        poolclass=StaticPool,
        execution_options={"schema_translate_map": {"banking": None}},
    )
    uid, cid = UUID(int=10), UUID(int=11)
    trace = []
    try:
        User.__table__.create(engine)
        OtpChallenge.__table__.create(engine)
        with Session(engine, expire_on_commit=True) as first:
            user = User(
                id=uid,
                email="test@example.com",
                full_name="Demo",
                password_hash="unused",
            )
            first.add(user)
            first.flush()
            record = OtpChallenge(
                id=cid,
                user_id=uid,
                purpose=OtpPurpose.password_reset,
                status=OtpStatus.sent,
                delivery_channel="email",
                destination_masked="****",
                code_hash="hash012345",
                attempt_count=4,
                max_attempts=5,
                send_count=1,
                max_sends=3,
                expires_at=datetime.now(timezone.utc) + timedelta(minutes=5),
            )
            first.add(record)
            first.flush()

            # Deterministic order, no sleeps, threads, or direct change of OTP state.
            @event.listens_for(first, "after_commit", once=True)
            def second_transaction(_):
                with Session(engine) as second:
                    saved = second.get(OtpChallenge, cid)
                    trace.extend([saved.status.value, saved.attempt_count])
                    otp.resend_otp(second, saved)
                    second.commit()

            try:
                otp.verify_otp(first, cid, "000000", OtpPurpose.password_reset)
            except HTTPException as exc:
                trace.extend(
                    [
                        exc.status_code,
                        exc.detail,
                        record.status.value,
                        record.attempt_count,
                        record.send_count,
                    ]
                )
                return "|".join(map(str, trace))
            return "Unexpected success"
    finally:
        engine.dispose()