"""仅向本地 SQLite 开发库添加独立转售演示数据，不修改已有用户或物品。"""

from datetime import timedelta
import json
import os
from pathlib import Path
import secrets
import sys


def main():
    root = Path(__file__).resolve().parents[1]
    os.chdir(root)
    sys.path.insert(0, str(root))

    from app.core.config import settings
    from app.core.database import SessionLocal
    from app.core.security import hash_password
    from app.models import FoundItem, User
    from app.models.trade import utcnow
    from PIL import Image

    if not settings.DATABASE_URL.startswith("sqlite:"):
        raise SystemExit("Demo seed only supports a local SQLite development database.")
    account_file = "e2e-accounts.json" if settings.DATABASE_URL.endswith("/dev.e2e.db") else "trade-demo-accounts.json"
    credentials = root / ".local" / account_file
    with SessionLocal() as db:
        if db.query(User).filter(User.student_no == "trade_demo_admin").first():
            print(f"Demo already exists. Local credentials: {credentials}")
            return
        accounts = []
        users = {}
        # 便携演示包使用固定账号，重新解压后仍可使用同一组学号/密码答辩。
        fixed_passwords = {
            "admin": "Demo!q00oehbG13RWT-1_",
            "finder": "Demo!oYrfODun6uVUJ5I5",
            "buyer": "Demo!X02CP3yYIAQXYYHu",
        }
        for name, role in [("admin", 1), ("finder", 0), ("buyer", 0)]:
            if account_file == "trade-demo-accounts.json":
                password = fixed_passwords[name]
            else:
                password = "Demo!" + secrets.token_urlsafe(12)
            user = User(student_no=f"trade_demo_{name}", phone=f"demo-{secrets.token_hex(6)}",
                        real_name=f"转售演示{name}", password_hash=hash_password(password), role=role)
            db.add(user)
            db.flush()
            users[name] = user
            accounts.append({"student_no": user.student_no, "password": password, "role": name, "id": user.id})
        upload = Path(settings.UPLOAD_DIR)
        upload.mkdir(parents=True, exist_ok=True)
        filename = f"trade_demo_{secrets.token_hex(8)}.png"
        Image.new("RGB", (320, 240), (63, 110, 157)).save(upload / filename)
        now = utcnow()
        found = FoundItem(finder_id=users["finder"].id, category_name="书包",
                          description="转售演示物品：蓝色书包。图片为演示占位图，上架前可替换。",
                          images=[f"/uploads/{filename}"], keep_status=0,
                          publicized_at=now - timedelta(days=settings.CLAIM_PERIOD_DAYS + 1),
                          claim_deadline_at=now - timedelta(days=1), expires_at=now + timedelta(days=30))
        db.add(found)
        db.flush()
        credentials.parent.mkdir(parents=True, exist_ok=True)
        credentials.write_text(json.dumps({"accounts": accounts, "source_found_id": found.id},
                                          ensure_ascii=False, indent=2), encoding="utf-8")
        db.commit()
    print(f"Created one overdue demo item. Local credentials: {credentials}")


if __name__ == "__main__":
    main()
