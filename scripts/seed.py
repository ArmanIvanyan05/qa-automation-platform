from sqlalchemy import select

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.entities import Project, User


def main() -> None:
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == "qa@example.test"))
        if user is None:
            user = User(
                email="qa@example.test", password_hash=hash_password("ChangeThisDemoPassword!")
            )
            db.add(user)
            db.flush()
            db.add(
                Project(
                    name="Demo API",
                    description="Optional local demo",
                    base_url="https://example.com",
                    owner_id=user.id,
                )
            )
            db.commit()


if __name__ == "__main__":
    main()
