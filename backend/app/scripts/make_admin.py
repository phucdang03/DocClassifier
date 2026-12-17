"""Nâng một tài khoản đã đăng ký lên admin.

Chạy:  python -m app.scripts.make_admin email@example.com
Docker: docker compose exec backend python -m app.scripts.make_admin email@example.com
"""

import sys

from sqlalchemy import select

from app.core.database import SessionLocal
from app.models.user import User


def main() -> int:
    if len(sys.argv) != 2:
        print("Cách dùng: python -m app.scripts.make_admin <email>")
        return 1
    email = sys.argv[1].strip().lower()
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == email))
        if user is None:
            print(f"Không tìm thấy người dùng: {email} (hãy đăng ký trước)")
            return 1
        user.role = "admin"
        db.commit()
        print(f"Đã nâng {email} lên admin")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
