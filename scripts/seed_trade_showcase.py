"""添加前端展示用的在售、待审及公示中虚构物品，已有记录不重置。"""

from datetime import timedelta
from decimal import Decimal
import os
from pathlib import Path
import sys

from PIL import Image, ImageDraw


def illustration(path, kind):
    colors = {"bag": ("#e4efeb", "#28685b"), "headphones": ("#e8edf7", "#3d527d"),
              "umbrella": ("#f5eadb", "#a15f27"), "bottle": ("#ede9f3", "#745e91")}
    background, ink = colors[kind]
    image = Image.new("RGB", (720, 540), background)
    draw = ImageDraw.Draw(image)
    draw.ellipse((170, 430, 550, 468), fill="#d5dad8")
    if kind == "bag":
        draw.rounded_rectangle((290, 92, 430, 195), radius=40, outline=ink, width=18)
        draw.rounded_rectangle((215, 150, 505, 440), radius=60, fill=ink)
        draw.rounded_rectangle((250, 300, 470, 410), radius=25, fill="#579385")
        draw.line((270, 325, 450, 325), fill="#d7e4dd", width=6)
        draw.rounded_rectangle((330, 210, 390, 245), radius=5, fill="#d7e4dd")
    elif kind == "headphones":
        draw.arc((205, 100, 515, 460), 175, 365, fill=ink, width=32)
        draw.arc((245, 140, 475, 460), 185, 355, fill="#9caed0", width=12)
        draw.rounded_rectangle((195, 275, 285, 420), radius=35, fill=ink)
        draw.rounded_rectangle((435, 275, 525, 420), radius=35, fill=ink)
    elif kind == "umbrella":
        draw.pieslice((150, 110, 570, 530), 180, 360, fill=ink)
        draw.line((360, 110, 360, 420), fill="#5c4c3b", width=12)
        draw.arc((300, 390, 366, 455), 0, 180, fill="#5c4c3b", width=12)
        draw.arc((260, 110, 460, 530), 180, 360, fill="#dbb280", width=5)
    else:
        draw.rounded_rectangle((285, 170, 435, 445), radius=35, fill=ink)
        draw.rounded_rectangle((292, 120, 428, 185), radius=16, fill="#a59ab5")
        draw.line((315, 205, 315, 395), fill="#cabfd7", width=9)
    image.save(path)


def main():
    root = Path(__file__).resolve().parents[1]
    os.chdir(root)
    sys.path.insert(0, str(root))
    from app.core.config import settings
    from app.core.database import SessionLocal
    from app.models import Category, FoundItem, LostItem, MatchRecord, User
    from app.models.trade import utcnow
    from app.services import match_service
    from app.services.circulation_service import CirculationService

    if not settings.DATABASE_URL.startswith("sqlite:"):
        raise SystemExit("Showcase seed only supports local SQLite.")
    upload = Path(settings.UPLOAD_DIR)
    upload.mkdir(parents=True, exist_ok=True)
    entries = [
        ("bag", "书包", "墨绿双肩书包", "25.00", "on_sale", "帆布面料，拉链完好，适合日常通勤。请在交付时核对实物。"),
        ("headphones", "耳机", "深蓝头戴式耳机", "45.00", "on_sale", "耳罩保存完整，已完成基础外观检查。功能请当面核验。"),
        ("umbrella", "雨伞", "焦糖色长柄雨伞", None, "draft", "雨伞已保管，公示期届满无人认领，等待管理员核实后定价。"),
        ("bottle", "水杯", "紫色保温杯", None, "claiming", "图书馆拾获，物品仍在公示认领期内。"),
    ]
    with SessionLocal() as db:
        finder = db.query(User).filter_by(student_no="trade_demo_finder").one_or_none()
        admin = db.query(User).filter_by(student_no="trade_demo_admin").one_or_none()
        buyer = db.query(User).filter_by(student_no="trade_demo_buyer").one_or_none()
        if finder is None or admin is None or buyer is None:
            raise SystemExit("Run scripts/seed_trade_demo.py first.")
        category_ids = {c.name: c.id for c in db.query(Category).all()}
        for kind, category, title, price, stage, description in entries:
            marker = f"[SHOWCASE_{kind}]"
            if db.query(FoundItem).filter(FoundItem.description.contains(marker)).first():
                continue
            filename = f"trade_showcase_{kind}.png"
            illustration(upload / filename, kind)
            now = utcnow()
            start = now if stage == "claiming" else now - timedelta(days=settings.CLAIM_PERIOD_DAYS + 1)
            # 补全类目/标签/地点字段：否则匹配召回（同类目或共享物品名词标签）找不到预置拾物。
            tags = [category] + (["图书馆"] if kind == "bottle" else [])
            found = FoundItem(finder_id=finder.id, category_id=category_ids.get(category),
                              category_name=category, tags=tags,
                              location="图书馆" if kind == "bottle" else None,
                              images=[f"/uploads/{filename}"],
                              description=f"{description} 【虚构演示物品，图片为示意插图】{marker}", keep_status=0,
                              publicized_at=start, claim_deadline_at=start + timedelta(days=settings.CLAIM_PERIOD_DAYS),
                              expires_at=now + timedelta(days=max(90, settings.CLAIM_PERIOD_DAYS)))
            db.add(found)
            db.flush()
            if stage != "claiming":
                service = CirculationService(db)
                product, reasons = service.create_draft(found.id)
                if product is None:
                    raise RuntimeError(reasons)
                product.title = title
                product.description = description + " 【演示物品，图片为示意插图】"
                product.seller_id = finder.id
                if price:
                    product.price = Decimal(price)
                    product.disposal_basis = "本地虚构演示数据，仅用于展示转售流程。"
                # 会话配置为 autoflush=False，approve 内部以 populate_existing 重读商品行；
                # 若不在审核前落盘，内存中刚填的价格/卖家会被旧快照覆盖而校验失败。
                db.flush()
                if stage == "on_sale":
                    service.approve(product.id, admin)
            db.commit()
            print(f"Added {title}: source={found.id}, stage={stage}")

        # 预置“认领中”的交接演示匹配：buyer 的失物 ↔ finder 的公示期水杯。
        # 新解压的便携包首次启动后，双方登录即可在“交接确认”直接演示双码验证。
        bottle = db.query(FoundItem).filter(FoundItem.description.contains("[SHOWCASE_bottle]")).first()
        if bottle is not None and (bottle.category_id is None or not bottle.tags or not bottle.location):
            bottle.category_id = bottle.category_id or category_ids.get("水杯")
            bottle.tags = bottle.tags or ["水杯", "图书馆"]
            bottle.location = bottle.location or "图书馆"
            db.commit()
        if bottle is not None and bottle.claim_deadline_at is not None and bottle.claim_deadline_at <= utcnow():
            # 如果旧库中水杯公示期已过，则重新打开认领窗口，保证交接演示可用。
            bottle.claim_deadline_at = utcnow() + timedelta(days=settings.CLAIM_PERIOD_DAYS)
            bottle.publicized_at = utcnow()
            bottle.status = 0
            db.commit()
        existing_lost = (
            db.query(LostItem)
            .filter(LostItem.publisher_id == buyer.id, LostItem.title == "图书馆丢失的水杯")
            .first()
        )
        if bottle is not None and existing_lost is None:
            now = utcnow()
            lost = LostItem(
                publisher_id=buyer.id,
                category_id=category_ids.get("水杯"),
                category_name="水杯",
                title="图书馆丢失的水杯",
                description="在图书馆丢了一个水杯，杯身浅色，带贴纸",
                images=[],
                tags=["图书馆", "水杯", "内含:书"],
                location="图书馆",
                status=2,  # 待认领（与认领后的状态一致）
                expires_at=now + timedelta(days=90),
            )
            db.add(lost)
            db.flush()
            match_service.USE_WORDNET = False
            score = round(float(match_service.MatchService().score(lost, bottle)), 2)
            db.add(
                MatchRecord(
                    lost_id=lost.id,
                    found_id=bottle.id,
                    match_score=score,
                    status=1,  # 认领中，可直接进入交接确认
                    flow_type=0,
                    claim_reason="杯身浅色并带有贴纸，在图书馆丢失，申请认领。",
                )
            )
            db.commit()
            print(f"Added handover demo match: lost={lost.id}, found={bottle.id}, score={score}")


if __name__ == "__main__":
    main()
