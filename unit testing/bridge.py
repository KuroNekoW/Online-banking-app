import os, sys, json, coverage, traceback, uuid, ast, inspect, textwrap
from datetime import datetime, timedelta, timezone
from pathlib import Path
from decimal import Decimal
from types import SimpleNamespace as Obj
from unittest.mock import MagicMock, patch
import jwt
from fastapi import HTTPException
from pydantic import ValidationError

root = Path(os.environ.get("BANK_BACKEND", "../backend")).resolve()
if not (root / "app/core/security.py").exists():
    if "BANK_BACKEND" in os.environ:
        raise FileNotFoundError(root)
    root = Path("snapshot").resolve()
sys.path.insert(0, str(root))
os.environ.update(
    DATABASE_URL="sqlite://",
    JWT_SECRET_KEY="isolated-test-key-only-0000000000000000",
    JWT_ALGORITHM="HS256",
    OTP_MAX_ATTEMPTS="5",
    ACCESS_TOKEN_MINUTES="15",
)
R = Path("reports")
R.mkdir(exist_ok=True)
files = [
    "core/security",
    "services/otp",
    "schemas/auth",
    "schemas/banking",
    "api/customer",
    "api/transfers",
]
cov = coverage.Coverage(
    branch=True,
    config_file=False,
    data_file=str(R / ".coverage"),
    include=[str(root / "app" / (x + ".py")) for x in files],
)
cov.start()
from app.core import security as sec
from app.services import otp
from app.schemas import auth as au, banking as ba
from app.api import customer as cu, transfers as tr
from app.db.models import OtpStatus as S, OtpPurpose as P, AccountStatus as A

uid = uuid.UUID(int=1)
other = uuid.UUID(int=2)
now = datetime.now(timezone.utc)


def run(fn, x):
    db = MagicMock()
    user = Obj(id=uid)
    if fn == "password":
        h = "bad" if x == "invalid_hash" else sec.hash_password("example")
        return sec.verify_password("other" if x == "wrong" else "example", h)
    if fn == "refresh":
        if x == "hash":
            return sec.hash_token("abc")
        a = sec.new_refresh_secret()
        return f"{len(a)}:{a!=sec.new_refresh_secret()}"
    if fn == "token":
        token = sec.create_access_token(uid, other, ["customer"])
        if x == "malformed":
            token = "invalid"
        if x in ("wrong_type", "expired"):
            token = jwt.encode(
                dict(
                    type="refresh" if x == "wrong_type" else "access",
                    exp=now + timedelta(days=-1 if x == "expired" else 1),
                ),
                sec.get_settings().jwt_secret_key,
                algorithm="HS256",
            )
        try:
            d = sec.decode_access_token(token)
        except jwt.InvalidTokenError as e:
            return type(e).__name__
        return (
            f"{d['type']}:{d['sub']==str(uid)}:{d['sid']==str(other)}:{d['roles'][0]}"
        )
    if fn == "mask":
        return otp.mask_destination(x)
    if fn in ("verify", "create", "resend"):
        with patch.object(otp, "deliver_otp") as mail, patch.object(
            otp, "hash_password", side_effect=lambda v: "hash" + v
        ), patch.object(
            otp, "verify_password", side_effect=lambda v, h: "hash" + v == h
        ):
            if fn == "verify" and x == "refresh_session":
                from refresh_case import check_refresh

                return check_refresh()
            if fn == "create":
                a = otp.create_otp(db, P.password_reset, "old", user_id=uid)
                dest, code = mail.call_args.args
                return f'{a.status.value}:{a.send_count}:{a.max_attempts}:{dest=="old"}:{code.isdigit() and len(code)==6}:{a.code_hash=="hash"+code}:{db.add.called and db.flush.called}'
            a = Obj(
                purpose=(
                    P.profile_change
                    if x in ("purpose", "profile", "no_pending")
                    else P.password_reset
                ),
                status={
                    "limit": S.rejected,
                    "rejected": S.rejected,
                    "verified": S.verified,
                    "used": S.consumed,
                }.get(x, S.sent),
                expires_at=now + timedelta(days=-1 if x == "expired" else 1),
                attempt_count={"limit": 5, "fourth": 3, "fifth": 4}.get(x, 0),
                max_attempts=5,
                code_hash="hash012345",
            )
            if fn == "verify":
                db.get.return_value = None if x == "missing" else a
                try:
                    otp.verify_otp(
                        db,
                        uid,
                        "000000" if x in ("wrong", "fourth", "fifth") else "012345",
                        P.password_reset,
                    )
                    result = "ok"
                except HTTPException as e:
                    result = str(e.status_code)
                return f'{result}:{"none" if x=="missing" else a.status.value}:{a.attempt_count}:{db.commit.call_count}'
            if x == "expired":
                a.status = S.expired
            a.attempt_count = 3
            a.send_count = 3 if x == "limit" else 1
            a.max_sends = 3
            a.next_resend_at = (
                now + timedelta(days=1)
                if x == "cooldown"
                else now if x == "past" else None
            )
            a.registration_request_id = uid if x in ("reg", "no_reg") else None
            a.transfer_id = (
                uid if x in ("transfer", "no_transfer", "no_owner") else None
            )
            a.user_id = (
                None
                if a.registration_request_id or a.transfer_id or x == "orphan"
                else uid
            )
            a.pending_email = "new" if x == "profile" else None
            db.get.side_effect = lambda t, i: (
                None
                if x in ("no_user", "no_reg", "no_transfer")
                or (x == "no_owner" and t == otp.User)
                else Obj(email="old", customer_id=uid)
            )
            otp.resend_otp(db, a)
            dest, code = mail.call_args.args
            return f'{a.status.value}:{a.send_count}:{a.attempt_count}:{dest}:{a.code_hash=="hash"+code and db.flush.called}'
    if fn == "balance":
        db.query.return_value.join.return_value.filter.return_value.scalar.return_value = (
            None if x == "null" else Decimal(x)
        )
        return cu.account_balance(db, uid)
    if fn in ("own", "get", "source"):
        owner = other if x == "other" else uid
        obj = (
            None
            if x == "missing"
            else Obj(
                id=uid,
                owner_id=owner,
                customer_id=owner,
                status=A.frozen if x == "frozen" else A.active,
            )
        )
        db.scalar.return_value = db.get.return_value = obj
        if fn == "own":
            v = cu.own_account(db, user, uid)
        if fn == "get":
            v = tr.get_own_transfer(db, user, uid, for_update=x == "locked_query")
        if fn == "source":
            with patch.object(tr, "account_balance", return_value=Decimal(100)):
                v = tr.validate_source(
                    db,
                    user,
                    uid,
                    Decimal({"insufficient": 101, "equal": 100}.get(x, 99)),
                    for_update=x == "locked_query",
                )
        return "ok" if v is obj and obj is not None else "missing"
    if fn == "serialize":
        v = tr.serialize(
            Obj(
                id=uid,
                reference="TRF-1",
                type=tr.TransferType(x),
                status=(
                    tr.TransferStatus.completed
                    if x == "internal"
                    else tr.TransferStatus.pending_external
                ),
                source_account_id=uid,
                destination_account_id=other if x == "internal" else None,
                amount=100,
                fee=0,
                currency="VND",
                description=None,
                created_at=now,
                completed_at=None,
            )
        )
        return f"{v.reference}:{v.type}:{v.status}:{v.amount}"
    if fn == "name":
        return ba.ProfileUpdate(full_name=None if x == "null" else x).full_name
    if fn == "profile_email":
        return ba.ProfileEmailChange(email=x).email
    model = {
        "amount": "TransferCreate",
        "uuid": "TransferCreate",
        "email": "RegisterRequest",
    }.get(fn, fn)
    cls = getattr(au, model, None) or getattr(ba, model)
    args = dict(
        identifier="abc",
        password="abcdefgh",
        phone="0900000000",
        full_name="Alice",
        email="a@example.com",
        challenge_id=uid,
        code="123456",
        current_password="abcdefgh",
        new_password="12345678",
        nickname="A",
        account_number="1234",
        account_name="Alice",
        source_account_id=uid,
        destination_account_number="1234",
        amount="10",
        idempotency_key=other,
    )
    args = {k: v for k, v in args.items() if k in cls.model_fields}
    if fn in ("email", "amount", "uuid"):
        args["idempotency_key" if fn == "uuid" else fn] = x
    else:
        k, n = x.split(":")
        args[k] = (
            n
            if k == "code"
            else (
                "1"
                if k in ("phone", "account_number", "destination_account_number")
                else "a"
            )
            * int(n)
        )
    cls(**args)
    return "valid"


def actual(fn, x):
    try:
        return str(run(fn, x))
    except HTTPException as e:
        return str(e.status_code) + (
            ":" + str(e.detail) if fn == "source" and e.status_code == 400 else ""
        )
    except ValidationError:
        return "invalid"
    except Exception:
        return traceback.format_exc()


rows = []
for line in sys.stdin:
    id, fn, x = json.loads(line)
    cov.switch_context(id)
    y = actual(fn, x)
    rows.append([id, fn, x, y])
    print(json.dumps([id, y]), flush=True)
cov.stop()
cov.save()
cov.json_report(outfile=str(R / "coverage.json"))
cov.xml_report(outfile=str(R / "coverage.xml"))
cov.html_report(directory=str(R / "htmlcov"))
(R / "actual.json").write_text(json.dumps(rows, indent=1))
# Independent check against branch arcs in the original source.
data = cov.get_data()
original = {}
for case, op, x, y in rows:
    if op not in ("source", "verify", "name"):
        continue
    target = {"source": tr, "verify": otp, "name": ba}[op]
    data.set_query_context(case)
    original[case] = sorted(data.arcs(str(Path(target.__file__).resolve())) or [])
data.set_query_contexts(None)
(R / "arcs.json").write_text(json.dumps(original, indent=1))
from paths import audit

audit(ba, tr, otp, rows, actual, R)