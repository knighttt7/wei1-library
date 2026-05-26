from django.db import migrations


def forwards(apps, schema_editor):
    Category = apps.get_model("library", "Category")
    Reader = apps.get_model("library", "Reader")
    Book = apps.get_model("library", "Book")
    BorrowRecord = apps.get_model("library", "BorrowRecord")
    LibraryRule = apps.get_model("library", "LibraryRule")

    category_map = {
        "历史": ["人类简史"],
        "科幻": ["三体"],
        "治愈": ["解忧杂货店", "小王子"],
        "文学": ["活着", "百年孤独", "追风筝的人", "平凡的世界", "围城", "月亮与六便士"],
        "推理": ["白夜行", "嫌疑人X的献身"],
        "商业": ["原则", "影响力", "定位", "浪潮之巅"],
        "成长": ["被讨厌的勇气", "把时间当作朋友"],
        "设计": ["设计中的设计"],
        "社科": ["乌合之众"],
    }

    categories = {}
    palette = {
        "历史": ("history", "#9a4d29"),
        "科幻": ("science-fiction", "#2d4a69"),
        "治愈": ("healing", "#2f7b59"),
        "文学": ("literature", "#7d5a3a"),
        "推理": ("mystery", "#61325f"),
        "商业": ("business", "#c87a45"),
        "成长": ("growth", "#b05a47"),
        "设计": ("design", "#caa45f"),
        "社科": ("social-science", "#47617d"),
    }
    for name, (slug, color) in palette.items():
        category, _ = Category.objects.get_or_create(
            name=name,
            defaults={"slug": slug, "theme_color": color, "description": f"{name}类馆藏"},
        )
        categories[name] = category

    for category_name, titles in category_map.items():
        Book.objects.filter(title__in=titles).update(category=categories[category_name], ai_tags=category_name)

    ai_copy = {
        "三体": ("宏大宇宙尺度下的文明碰撞，是科幻入门和重读都很过瘾的一本。", "科幻,文明,宇宙,中国科幻"),
        "人类简史": ("用极高密度重新梳理人类发展脉络，适合想快速建立通识视角的读者。", "历史,通识,文明,社会"),
        "平凡的世界": ("在普通人的奋斗里看见时代力量，是非常适合长线阅读的现实主义代表作。", "文学,现实主义,成长,中国文学"),
        "设计中的设计": ("设计专业和非设计专业都能读懂的一本设计思维启发书。", "设计,审美,创意,方法"),
        "浪潮之巅": ("如果你想看科技公司如何起落，这本书兼具故事性与行业视角。", "科技,商业,互联网,企业"),
    }
    for title, (summary, tags) in ai_copy.items():
        Book.objects.filter(title=title).update(ai_summary=summary, ai_tags=tags)

    readers = [
        ("R2026001", "林知夏", "13800131001", "软件工程 1 班"),
        ("R2026002", "周明哲", "13800131002", "市场部"),
        ("R2026003", "陈语桐", "13800131003", "产品设计组"),
        ("R2026004", "郭星辰", "13800131004", "数据分析部"),
        ("R2026005", "许嘉禾", "13800131005", "研究生院"),
    ]
    reader_map = {}
    for code, name, phone, department in readers:
        reader, _ = Reader.objects.get_or_create(
            reader_code=code,
            defaults={"name": name, "phone": phone, "department": department, "email": "", "status": "active"},
        )
        reader_map[name] = reader

    LibraryRule.objects.get_or_create(
        name="默认规则",
        defaults={"max_books_per_reader": 4, "borrow_days": 21, "daily_fine": "0.80"},
    )

    for record in BorrowRecord.objects.filter(reader__isnull=True):
        if record.borrower_name in reader_map:
            record.reader = reader_map[record.borrower_name]
            record.daily_fine_snapshot = "0.80"
            record.save(update_fields=["reader", "daily_fine_snapshot"])


def backwards(apps, schema_editor):
    Category = apps.get_model("library", "Category")
    Reader = apps.get_model("library", "Reader")
    LibraryRule = apps.get_model("library", "LibraryRule")
    Category.objects.all().delete()
    Reader.objects.filter(reader_code__startswith="R2026").delete()
    LibraryRule.objects.filter(name="默认规则").delete()


class Migration(migrations.Migration):
    dependencies = [
        ("library", "0004_library_upgrade"),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
