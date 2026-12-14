from app.core.security import verify_password
from app.services.auth_service import EmailAlreadyExists, create_admin_user


async def test_create_admin_user_success(db_session):
    user = await create_admin_user(
        db_session,
        email="cli-admin@test.local",
        password="AdminPass1!",
        phone="+70000000099",
        full_name="CLI Admin",
    )
    assert user.is_admin is True
    assert user.email == "cli-admin@test.local"
    assert user.phone == "+70000000099"
    assert user.full_name == "CLI Admin"
    assert verify_password("AdminPass1!", user.hashed_password)


async def test_create_admin_user_duplicate_email(db_session):
    await create_admin_user(
        db_session,
        email="dup@test.local",
        password="AdminPass1!",
        phone="+70000000098",
    )
    import pytest

    with pytest.raises(EmailAlreadyExists):
        await create_admin_user(
            db_session,
            email="dup@test.local",
            password="AdminPass1!",
            phone="+70000000097",
        )
