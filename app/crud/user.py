from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.securiy import get_password_hash, verify_password
from app.models.user import User


def get_user_by_username(db: Session, username: str):
    stmt = select(User).where(User.username == username)
    return db.execute(stmt).scalar()


def get_user_by_username_password(db: Session, username: str, password: str):
    stmt = select(User).where(
        User.username == username, User.password == password,
    )
    return db.execute(stmt).scalar()


def get_user_by_email(db: Session, email: str):
    stmt = select(User).where(User.email == email)
    return db.execute(stmt).scalar()


def create_user(db: Session, username: str, email: str, password: str):
    db_user = User(username=username, email=email, password=get_password_hash(password))

    db.add(db_user)
    db.commit()
    db.refresh(db_user)

    return db_user


def authenticate_user(db: Session, username: str, password: str):
    db_user = get_user_by_username(db, username)
    if not db_user:
        return None

    if not verify_password(password, db_user.password):
        return None

    return db_user


# if __name__ == '__main__':
#     from db.session import get_db
#
#     db = next(get_db())
#     # print(type(db))
#     create_user(db, username='tom', email='tom@qq.com', password='1')
#
#     print("--->", get_user_by_username(db, username='tom'))
#     print("--->", get_user_by_email(db, email='tom@qq.com'))
#     print("--->", get_user_by_username_password(db, username='tom', password='1'))
