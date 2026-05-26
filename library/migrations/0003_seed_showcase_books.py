from datetime import timedelta
from urllib.parse import quote

from django.db import migrations
from django.utils import timezone


BOOKS = [
    ("B1001", "人类简史", "尤瓦尔·赫拉利", "中信出版社", "A-01", 8, 5, "从认知革命到科技时代，梳理人类文明的核心演进。"),
    ("B1002", "三体", "刘慈欣", "重庆出版社", "A-02", 10, 6, "中国科幻代表作，描绘文明碰撞、宇宙尺度和生存选择。"),
    ("B1003", "解忧杂货店", "东野圭吾", "南海出版公司", "A-03", 7, 3, "跨越时间的回信与善意，温暖又带一点悬念。"),
    ("B1004", "活着", "余华", "作家出版社", "A-04", 6, 2, "朴素却有力量的生命故事，适合长期陈列与借阅。"),
    ("B1005", "百年孤独", "加西亚·马尔克斯", "南海出版公司", "A-05", 9, 4, "魔幻现实主义经典，书架辨识度很高。"),
    ("B1006", "小王子", "圣埃克苏佩里", "人民文学出版社", "A-06", 12, 9, "适合全年龄阅读的寓言式作品。"),
    ("B1007", "追风筝的人", "卡勒德·胡赛尼", "上海人民出版社", "A-07", 7, 5, "关于友谊、亏欠与和解的长线畅销书。"),
    ("B1008", "白夜行", "东野圭吾", "南海出版公司", "A-08", 8, 2, "悬疑感强，借阅活跃，适合首页展示。"),
    ("B1009", "嫌疑人X的献身", "东野圭吾", "南海出版公司", "A-09", 8, 4, "推理与情感并重，借阅转化很高。"),
    ("B1010", "月亮与六便士", "毛姆", "浙江文艺出版社", "A-10", 6, 3, "有关理想、现实和极端自我选择。"),
    ("B1011", "围城", "钱钟书", "人民文学出版社", "B-01", 5, 1, "现代文学常借书目，文字风格鲜明。"),
    ("B1012", "原则", "瑞·达利欧", "中信出版社", "B-02", 9, 8, "商业与个人决策类图书中非常稳定的一本。"),
    ("B1013", "影响力", "罗伯特·西奥迪尼", "万卷出版公司", "B-03", 7, 5, "心理与行为经济学方向的热门书。"),
    ("B1014", "被讨厌的勇气", "岸见一郎", "机械工业出版社", "B-04", 8, 6, "心理成长类常年热借。"),
    ("B1015", "平凡的世界", "路遥", "北京十月文艺出版社", "B-05", 10, 7, "长篇现实主义代表作，适合重点推荐。"),
    ("B1016", "设计中的设计", "原研哉", "山东人民出版社", "B-06", 4, 2, "设计类书籍，页面展示感强。"),
    ("B1017", "乌合之众", "古斯塔夫·勒庞", "中央编译出版社", "B-07", 6, 4, "群体心理学经典读物。"),
    ("B1018", "定位", "艾·里斯", "机械工业出版社", "B-08", 6, 5, "营销和品牌方向的经典。"),
    ("B1019", "浪潮之巅", "吴军", "人民邮电出版社", "B-09", 9, 6, "科技企业发展史，适合程序员用户。"),
    ("B1020", "把时间当作朋友", "李笑来", "电子工业出版社", "B-10", 8, 6, "时间管理与成长方法论。"),
]

GRADIENTS = [
    ("#9a4d29", "#e4a95f"),
    ("#2d4a69", "#7ec8d4"),
    ("#51326a", "#d88ab0"),
    ("#215c53", "#8fd3a8"),
    ("#7a2c38", "#ffb38f"),
    ("#5e4f2f", "#f1d48a"),
    ("#1f3f72", "#95c8ff"),
    ("#7d3d18", "#ffcc7a"),
]


def build_cover(title, author, index):
    color_a, color_b = GRADIENTS[index % len(GRADIENTS)]
    first = title[:4]
    svg = f"""
    <svg xmlns='http://www.w3.org/2000/svg' width='520' height='760' viewBox='0 0 520 760'>
        <defs>
            <linearGradient id='g' x1='0' y1='0' x2='1' y2='1'>
                <stop stop-color='{color_a}' offset='0%'/>
                <stop stop-color='{color_b}' offset='100%'/>
            </linearGradient>
        </defs>
        <rect width='520' height='760' rx='36' fill='url(#g)'/>
        <rect x='34' y='34' width='452' height='692' rx='28' fill='rgba(255,255,255,0.08)' stroke='rgba(255,255,255,0.28)'/>
        <text x='56' y='118' font-size='28' fill='rgba(255,248,239,0.82)' font-family='Microsoft YaHei'>Library Edition</text>
        <text x='56' y='280' font-size='62' fill='white' font-weight='700' font-family='Microsoft YaHei'>{first}</text>
        <text x='56' y='360' font-size='34' fill='rgba(255,255,255,0.92)' font-family='Microsoft YaHei'>{author}</text>
        <circle cx='420' cy='114' r='46' fill='rgba(255,255,255,0.12)'/>
        <circle cx='408' cy='548' r='88' fill='rgba(255,255,255,0.10)'/>
        <path d='M58 612 C180 540, 282 690, 446 608' stroke='rgba(255,255,255,0.33)' stroke-width='8' fill='none'/>
    </svg>
    """.strip()
    return "data:image/svg+xml;utf8," + quote(svg)


def seed_books(apps, schema_editor):
    Book = apps.get_model("library", "Book")
    BorrowRecord = apps.get_model("library", "BorrowRecord")
    today = timezone.localdate()

    created_books = []
    for index, (isbn, title, author, publisher, location, total, available, description) in enumerate(BOOKS):
        book, _ = Book.objects.update_or_create(
            isbn=isbn,
            defaults={
                "title": title,
                "author": author,
                "publisher": publisher,
                "cover_url": build_cover(title, author, index),
                "total_quantity": total,
                "available_quantity": available,
                "location": location,
                "description": description,
            },
        )
        created_books.append(book)

    samples = [
        (created_books[1], "李敏", "13800138001", 12),
        (created_books[4], "王晨", "13800138002", 8),
        (created_books[10], "赵楠", "13800138003", 18),
    ]

    for book, borrower_name, phone, days_ago in samples:
        BorrowRecord.objects.update_or_create(
            book=book,
            borrower_name=borrower_name,
            status="borrowed",
            defaults={
                "borrower_phone": phone,
                "borrower_email": "",
                "borrowed_at": today - timedelta(days=days_ago),
                "due_date": today - timedelta(days=max(days_ago - 14, -2)),
                "returned_at": None,
                "notes": "系统预置借阅记录",
            },
        )


def unseed_books(apps, schema_editor):
    Book = apps.get_model("library", "Book")
    BorrowRecord = apps.get_model("library", "BorrowRecord")
    isbns = [item[0] for item in BOOKS]
    BorrowRecord.objects.filter(book__isbn__in=isbns, notes="系统预置借阅记录").delete()
    Book.objects.filter(isbn__in=isbns).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("library", "0002_book_cover_url"),
    ]

    operations = [
        migrations.RunPython(seed_books, unseed_books),
    ]
