from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_current_user

from app.db.models import (
    Account,
    AuditLog,
    Beneficiary,
    Notification,
    Transaction,
    TransactionEntry,
    TransactionStatus,
    Transfer,
    User,
    OtpChallenge,
    OtpPurpose,
    OtpStatus,
)

from app.db.session import get_db

from app.schemas.auth import ChallengeResponse

from app.schemas.banking import (
    AccountResponse,
    BeneficiaryInput,
    ProfileEmailChange,
    ProfileEmailChangeConfirm,
    ProfileUpdate,
)

from app.services.otp import create_otp, verify_otp


router = APIRouter(tags=["customer"])


# =========================================================
# ACCOUNT HELPER FUNCTIONS
# =========================================================

def account_balance(
    db: Session,
    account_id: UUID,
) -> Decimal:

    return db.query(
        func.coalesce(
            func.sum(TransactionEntry.amount),
            0,
        )
    ).join(Transaction).filter(
        TransactionEntry.account_id == account_id,
        Transaction.status == TransactionStatus.posted,
    ).scalar() or Decimal("0")


def own_account(
    db: Session,
    user: User,
    account_id: UUID,
) -> Account:

    account = db.get(Account, account_id)

    if account is None or account.owner_id != user.id:
        raise HTTPException(
            status_code=404,
            detail="Account not found",
        )

    return account


def serialize_account(
    db: Session,
    account: Account,
) -> AccountResponse:

    return AccountResponse(
        id=account.id,
        account_number=account.account_number,
        currency=account.currency,
        status=account.status.value,
        balance=account_balance(db, account.id),
        updated_at=account.created_at,
    )


# =========================================================
# USER PROFILE
# =========================================================

@router.get("/profile")
def get_profile(
    current_user: User = Depends(get_current_user),
) -> dict:

    return {
        "id": current_user.id,
        "email": current_user.email,
        "phone": current_user.phone,
        "username": current_user.username,
        "full_name": current_user.full_name,
        "status": current_user.status.value,
    }


@router.patch("/profile")
def update_profile(
    payload: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:

    if payload.full_name is None:
        raise HTTPException(
            status_code=400,
            detail="No profile fields were provided",
        )

    # full_name has already been validated above.

    current_user.full_name = payload.full_name

    db.commit()

    return get_profile(current_user)


# =========================================================
# EMAIL CHANGE REQUEST
# =========================================================

@router.post(
    "/profile/email-change",
    response_model=ChallengeResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def request_profile_email_change(
    payload: ProfileEmailChange,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChallengeResponse:

    new_email = str(payload.email).strip().lower()

    if new_email == current_user.email.lower():
        raise HTTPException(
            status_code=400,
            detail="New email must differ from the current email",
        )

    if db.query(User).filter(
        User.email == new_email
    ).first():

        raise HTTPException(
            status_code=409,
            detail="Email is already registered",
        )

    challenge = create_otp(
        db,
        OtpPurpose.profile_change,
        new_email,
        user_id=current_user.id,
        pending_email=new_email,
    )

    db.commit()

    return ChallengeResponse(
        challenge_id=challenge.id,
        expires_at=challenge.expires_at,
        message="Verification code sent to the new email address",
    )


# =========================================================
# EMAIL CHANGE CONFIRMATION
# =========================================================

@router.post("/profile/email-change/confirm")
def confirm_profile_email_change(
    payload: ProfileEmailChangeConfirm,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:

    challenge = db.query(OtpChallenge).filter(
        OtpChallenge.id == payload.challenge_id,
        OtpChallenge.user_id == current_user.id,
        OtpChallenge.purpose == OtpPurpose.profile_change,
    ).with_for_update().first()

    if challenge is None or not challenge.pending_email:

        raise HTTPException(
            status_code=400,
            detail="Invalid or expired email change request",
        )

    verified = verify_otp(
        db,
        challenge.id,
        payload.code,
        OtpPurpose.profile_change,
    )

    new_email = challenge.pending_email

    existing = db.query(User).filter(
        User.email == new_email,
        User.id != current_user.id,
    ).first()

    if existing:
        raise HTTPException(
            status_code=409,
            detail="Email is already registered",
        )

    previous_email = current_user.email

    current_user.email = new_email

    verified.status = OtpStatus.consumed
    verified.consumed_at = datetime.now(timezone.utc)

    db.add(
        AuditLog(
            actor_user_id=current_user.id,
            action="profile.email_change",
            target_type="user",
            target_id=current_user.id,
            metadata_={
                "previous_email": previous_email,
                "new_email": new_email,
            },
        )
    )

    db.commit()

    return get_profile(current_user)


# =========================================================
# ACCOUNT MANAGEMENT
# =========================================================

@router.get(
    "/accounts",
    response_model=list[AccountResponse],
)
def list_accounts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AccountResponse]:

    accounts = db.query(Account).filter(
        Account.owner_id == current_user.id,
    ).order_by(
        Account.created_at,
    ).all()

    return [
        serialize_account(db, account)
        for account in accounts
    ]


@router.get(
    "/accounts/{account_id}",
    response_model=AccountResponse,
)
def get_account(
    account_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AccountResponse:

    account = own_account(
        db,
        current_user,
        account_id,
    )

    return serialize_account(db, account)


@router.get("/accounts/{account_id}/balance")
def get_balance(
    account_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:

    account = own_account(
        db,
        current_user,
        account_id,
    )

    return {
        "account_id": account.id,
        "balance": account_balance(db, account.id),
        "currency": account.currency,
        "as_of": datetime.now(timezone.utc),
    }


# =========================================================
# BENEFICIARY MANAGEMENT
# =========================================================

@router.get(
    "/beneficiaries",
    response_model=None,
)
def list_beneficiaries(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Beneficiary]:

    return db.query(Beneficiary).filter(
        Beneficiary.owner_id == current_user.id,
    ).order_by(
        Beneficiary.created_at.desc(),
    ).all()


def save_beneficiary(
    db: Session,
    owner_id: UUID,
    payload: BeneficiaryInput,
    beneficiary_id: UUID | None = None,
) -> Beneficiary:

    # Serialize beneficiary changes for the same owner.

    db.scalar(
        select(User.id)
        .where(User.id == owner_id)
        .with_for_update()
    )

    item = None

    # Verify ownership when updating.

    if beneficiary_id is not None:

        item = db.query(Beneficiary).filter(
            Beneficiary.id == beneficiary_id,
            Beneficiary.owner_id == owner_id,
        ).with_for_update().first()

        if item is None:

            raise HTTPException(
                status_code=404,
                detail="Beneficiary not found",
            )

    # Check duplicate destination.

    duplicates = db.query(Beneficiary.id).filter(
        Beneficiary.owner_id == owner_id,
        Beneficiary.account_number == payload.account_number,
        Beneficiary.bank_code == payload.bank_code,
    )

    if beneficiary_id is not None:

        duplicates = duplicates.filter(
            Beneficiary.id != beneficiary_id,
        )

    if duplicates.first() is not None:

        raise HTTPException(
            status_code=409,
            detail="Beneficiary already exists",
        )

    # Create beneficiary if required.

    if item is None:

        item = Beneficiary(
            owner_id=owner_id,
        )

        db.add(item)

    # Apply changes.

    for key, value in payload.model_dump().items():

        setattr(item, key, value)

    item.is_internal = db.query(Account.id).filter(
        Account.account_number == payload.account_number,
    ).first() is not None

    # Save and handle database conflicts.

    try:

        db.commit()

    except IntegrityError as exc:

        db.rollback()

        diag = getattr(
            exc.orig,
            "diag",
            None,
        )

        constraint_name = getattr(
            diag,
            "constraint_name",
            None,
        )

        if constraint_name == "uq_beneficiary_destination":

            raise HTTPException(
                status_code=409,
                detail="Beneficiary already exists",
            ) from exc

        raise

    db.refresh(item)

    return item


@router.post(
    "/beneficiaries",
    status_code=status.HTTP_201_CREATED,
    response_model=None,
)
def create_beneficiary(
    payload: BeneficiaryInput,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Beneficiary:

    return save_beneficiary(
        db,
        current_user.id,
        payload,
    )


@router.patch(
    "/beneficiaries/{beneficiary_id}",
    response_model=None,
)
def update_beneficiary(
    beneficiary_id: UUID,
    payload: BeneficiaryInput,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Beneficiary:

    return save_beneficiary(
        db,
        current_user.id,
        payload,
        beneficiary_id,
    )


@router.delete(
    "/beneficiaries/{beneficiary_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_beneficiary(
    beneficiary_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:

    item = db.get(
        Beneficiary,
        beneficiary_id,
    )

    if item is None or item.owner_id != current_user.id:

        raise HTTPException(
            status_code=404,
            detail="Beneficiary not found",
        )

    db.delete(item)

    db.commit()


# =========================================================
# NOTIFICATIONS
# =========================================================

@router.get("/notifications")
def list_notifications(
    unread_only: bool = False,
    limit: int = Query(default=50, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:

    query = db.query(Notification).filter(
        Notification.user_id == current_user.id,
    )

    if unread_only:

        query = query.filter(
            Notification.read_at.is_(None),
        )

    items = query.order_by(
        Notification.created_at.desc(),
    ).limit(limit).all()

    unread_count = db.query(Notification).filter(
        Notification.user_id == current_user.id,
        Notification.read_at.is_(None),
    ).count()

    return {
        "unread_count": unread_count,

        "items": [
            {
                "id": item.id,
                "user_id": item.user_id,
                "type": item.type.value,
                "title": item.title,
                "body": item.body,
                "read_at": item.read_at,
                "created_at": item.created_at,
                "transfer_id": item.transfer_id,
            }
            for item in items
        ],
    }


@router.post(
    "/notifications/{notification_id}/read",
    status_code=status.HTTP_204_NO_CONTENT,
)
def mark_notification_read(
    notification_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:

    item = db.get(
        Notification,
        notification_id,
    )

    if item is None or item.user_id != current_user.id:

        raise HTTPException(
            status_code=404,
            detail="Notification not found",
        )

    item.read_at = datetime.now(timezone.utc)

    db.commit()


# =========================================================
# TRANSACTION HISTORY
# =========================================================

@router.get("/transactions")
def list_transactions(
    account_id: UUID | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    direction: Literal["credit", "debit"] | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:

    if start_date and end_date and start_date > end_date:

        raise HTTPException(
            status_code=400,
            detail="Start date must not be after end date",
        )

    accounts = db.query(Account.id).filter(
        Account.owner_id == current_user.id,
    )

    if account_id is not None:

        own_account(
            db,
            current_user,
            account_id,
        )

        accounts = accounts.filter(
            Account.id == account_id,
        )

    query = (
        db.query(Transaction)
        .options(
            selectinload(Transaction.entries)
        )
        .join(TransactionEntry)
        .filter(
            TransactionEntry.account_id.in_(accounts)
        )
        .distinct()
    )

    vietnam_tz = timezone(
        timedelta(hours=7)
    )

    if start_date:

        query = query.filter(
            Transaction.created_at >= datetime.combine(
                start_date,
                time.min,
                vietnam_tz,
            )
        )

    if end_date:

        query = query.filter(
            Transaction.created_at < datetime.combine(
                end_date + timedelta(days=1),
                time.min,
                vietnam_tz,
            )
        )

    if direction == "credit":

        query = query.filter(
            TransactionEntry.account_id.in_(accounts),
            TransactionEntry.amount > 0,
        )

    elif direction == "debit":

        query = query.filter(
            TransactionEntry.account_id.in_(accounts),
            TransactionEntry.amount < 0,
        )

    total = query.count()

    items = query.order_by(
        Transaction.created_at.desc(),
    ).offset(
        (page - 1) * page_size
    ).limit(
        page_size
    ).all()

    return {
        "page": page,
        "page_size": page_size,
        "total": total,
        "items": [
            serialize_transaction(item)
            for item in items
        ],
    }


def serialize_transaction(
    transaction: Transaction,
) -> dict:

    return {
        "id": transaction.id,
        "reference": transaction.reference,
        "status": transaction.status.value,
        "description": transaction.description,
        "transfer_id": transaction.transfer_id,
        "created_at": transaction.created_at,
        "posted_at": transaction.posted_at,

        "entries": [
            {
                "id": entry.id,
                "account_id": entry.account_id,
                "amount": entry.amount,
            }
            for entry in transaction.entries
        ],
    }


# =========================================================
# TRANSACTION DETAILS
# =========================================================

@router.get(
    "/transactions/{transaction_id}",
    response_model=None,
)
def transaction_detail(
    transaction_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:

    transaction = (
        db.query(Transaction)
        .options(
            selectinload(Transaction.entries)
        )
        .filter(
            Transaction.id == transaction_id
        )
        .first()
    )

    if transaction is None:

        raise HTTPException(
            status_code=404,
            detail="Transaction not found",
        )

    owned_accounts = {
        account.id: account
        for account in current_user.accounts
    }

    owned_entries = [
        entry
        for entry in transaction.entries
        if entry.account_id in owned_accounts
    ]

    if not owned_entries:

        raise HTTPException(
            status_code=404,
            detail="Transaction not found",
        )

    own_entry = owned_entries[0]

    counterparty = next(
        (
            entry
            for entry in transaction.entries
            if entry.id != own_entry.id
        ),
        None,
    )

    counterparty_details = None

    if counterparty is not None:

        counterparty_account = db.get(
            Account,
            counterparty.account_id,
        )

        if counterparty_account is not None:

            counterparty_owner = db.get(
                User,
                counterparty_account.owner_id,
            )

            is_owned_account = (
                counterparty_account.id in owned_accounts
            )

            counterparty_number = (
                counterparty_account.account_number
            )

            counterparty_details = {

                "name": (
                    counterparty_owner.full_name
                    if counterparty_owner
                    else None
                ),

                "account_number": (
                    counterparty_number
                    if is_owned_account
                    else None
                ),

                "account_number_masked": (
                    None
                    if is_owned_account
                    else f"••••{counterparty_number[-4:]}"
                ),
            }

    transfer = (
        db.get(
            Transfer,
            transaction.transfer_id,
        )
        if transaction.transfer_id
        else None
    )

    transaction_type = (
        f"{transfer.type.value}_transfer"
        if transfer
        else "ledger"
    )

    return serialize_transaction(transaction) | {
        "amount": abs(own_entry.amount),
        "direction": (
            "credit"
            if own_entry.amount > 0
            else "debit"
        ),
        "account_number": (
            owned_accounts[own_entry.account_id].account_number
        ),
        "transaction_type": transaction_type,
        "counterparty": counterparty_details,
    }