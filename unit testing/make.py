from collections import Counter

c = Counter()
out = open("Tests/cases.tsv", "w")
print("ID", "Function", "Input", "Expected", sep="\t", file=out)


def cases(group, fn, *rows):
    for r in rows:
        x, y = r.split("=", 1)
        c[group] += 1
        print(f"UT-{group}-{c[group]:03}", fn, x, y, sep="\t", file=out)


def bounds(g, fn, k, lo, hi):
    cases(
        g,
        fn,
        *[
            f"{k}:{n}=" + ("valid" if lo <= n <= hi else "invalid")
            for n in sorted(set([lo - 1, lo, lo + 1, hi - 1, hi, hi + 1]))
            if n >= 0
        ],
    )


cases("SEC", "password", "correct=True", "wrong=False", "invalid_hash=False")
cases(
    "SEC",
    "refresh",
    "generate=64:True",
    "hash=ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
)
cases(
    "SEC",
    "token",
    "access=access:True:True:customer",
    "wrong_type=InvalidTokenError",
    "expired=ExpiredSignatureError",
    "malformed=DecodeError",
)
cases("OTP", "mask", "abc=abc", "1234=1234", "12345=*2345", "123456789=*****6789")
cases("OTP", "create", "user=sent:1:5:True:True:True:True")
cases(
    "OTP",
    "verify",
    "missing=400:none:0:0",
    "purpose=400:sent:0:0",
    "limit=400:rejected:5:0",
    "rejected=400:rejected:0:0",
    "used=400:consumed:0:0",
    "expired=400:expired:0:1",
    "verified=ok:verified:0:0",
    "wrong=400:sent:1:1",
    "fourth=400:sent:4:1",
    "fifth=400:rejected:5:1",
    "valid=ok:verified:0:0",
)
cases(
    "OTP",
    "resend",
    "used=400",
    "limit=429",
    "cooldown=429",
    *[
        x + "=400"
        for x in [
            "orphan",
            "no_reg",
            "no_user",
            "no_transfer",
            "no_owner",
            "no_pending",
        ]
    ],
    *[
        x + "=sent:2:0:" + ("new" if x == "profile" else "old") + ":True"
        for x in ["reg", "user", "profile", "transfer", "past", "rejected", "expired"]
    ],
)
for args in [
    ("LoginRequest", "identifier", 3, 320),
    ("LoginRequest", "password", 8, 128),
    ("LoginRequest", "device_id", 0, 255),
    ("RefreshRequest", "refresh_token", 40, 255),
    ("RegisterRequest", "phone", 8, 32),
    ("RegisterRequest", "full_name", 2, 150),
    ("RegisterRequest", "password", 8, 128),
    ("PasswordResetConfirmRequest", "new_password", 8, 128),
    ("ChangePasswordRequest", "current_password", 8, 128),
    ("ChangePasswordRequest", "new_password", 8, 128),
]:
    bounds("AUTH", *args)
cases("AUTH", "email", "a@example.com=valid", "abc=invalid", "x@=invalid")
for group, model in [
    ("AUTH", "OtpVerifyRequest"),
    ("BANK", "OtpCode"),
    ("BANK", "ProfileEmailChangeConfirm"),
]:
    cases(
        group,
        model,
        "code:12345=invalid",
        "code:012345=valid",
        "code:1234567=invalid",
        "code:12345X=invalid",
    )
cases(
    "BANK",
    "name",
    "null=None",
    " A =invalid",
    "  =invalid",
    "  Nguyen   Van A  =Nguyen Van A",
    "An=An",
)
cases("BANK", "profile_email", "NEW@Example.COM=new@example.com", "invalid=invalid")
for args in [
    ("BeneficiaryInput", "nickname", 1, 100),
    ("BeneficiaryInput", "account_number", 4, 34),
    ("BeneficiaryInput", "account_name", 2, 150),
    ("BeneficiaryInput", "bank_code", 0, 32),
    ("TransferCreate", "description", 0, 255),
    ("TransferCreate", "destination_account_number", 4, 34),
    ("RoleAssignment", "role_code", 3, 50),
]:
    bounds("BANK", *args)
cases(
    "BANK",
    "amount",
    "-1=invalid",
    "0=invalid",
    "0.00001=invalid",
    "0.0001=valid",
    "1=valid",
    "49999999=valid",
    "50000000=valid",
    "50000000.0001=invalid",
    "50000001=invalid",
    "abc=invalid",
)
cases("BANK", "uuid", "bad=invalid")
cases("CUST", "balance", "1000=1000", "0=0", "null=0")
cases("CUST", "own", "mine=ok", "other=404", "missing=404")
cases("TRF", "get", "mine=ok", "other=404", "missing=404", "locked_query=ok")
cases(
    "TRF",
    "source",
    "mine=ok",
    "locked_query=ok",
    "other=404",
    "missing=404",
    "frozen=400:Source account is not active",
    "insufficient=400:Insufficient available balance",
    "equal=ok",
)
cases(
    "TRF",
    "serialize",
    "internal=TRF-1:internal:completed:100",
    "interbank=TRF-1:interbank:pending_external:100",
)
cases(
    "OTP",
    "verify",
    "refresh_session=rejected|5|400|Invalid or expired OTP challenge|sent|0|2",
)
print(c)