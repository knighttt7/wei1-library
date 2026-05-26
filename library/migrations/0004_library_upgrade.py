from decimal import Decimal

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("library", "0003_seed_showcase_books"),
    ]

    operations = [
        migrations.CreateModel(
            name="Category",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=80, unique=True, verbose_name="分类名称")),
                ("slug", models.SlugField(blank=True, max_length=100, unique=True, verbose_name="分类标识")),
                ("description", models.TextField(blank=True, verbose_name="分类说明")),
                ("theme_color", models.CharField(blank=True, default="#8f4e28", max_length=20, verbose_name="主题色")),
            ],
            options={"ordering": ["name"], "verbose_name": "图书分类", "verbose_name_plural": "图书分类"},
        ),
        migrations.CreateModel(
            name="LibraryRule",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(default="默认规则", max_length=80, verbose_name="规则名称")),
                ("max_books_per_reader", models.PositiveIntegerField(default=3, verbose_name="每位读者最多可借")),
                ("borrow_days", models.PositiveIntegerField(default=14, verbose_name="默认借阅天数")),
                ("daily_fine", models.DecimalField(decimal_places=2, default=Decimal("0.50"), max_digits=8, verbose_name="逾期每日罚金")),
                ("updated_at", models.DateTimeField(auto_now=True, verbose_name="更新时间")),
            ],
            options={"verbose_name": "借阅规则", "verbose_name_plural": "借阅规则"},
        ),
        migrations.CreateModel(
            name="Reader",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=80, verbose_name="读者姓名")),
                ("reader_code", models.CharField(max_length=30, unique=True, verbose_name="读者编号")),
                ("phone", models.CharField(blank=True, max_length=30, verbose_name="联系电话")),
                ("email", models.EmailField(blank=True, max_length=254, verbose_name="邮箱")),
                ("department", models.CharField(blank=True, max_length=100, verbose_name="所属部门/班级")),
                ("status", models.CharField(choices=[("active", "正常"), ("suspended", "已暂停")], default="active", max_length=20, verbose_name="状态")),
                ("max_borrow_limit", models.PositiveIntegerField(blank=True, help_text="留空时自动使用系统借阅规则。", null=True, verbose_name="个人借阅上限")),
                ("notes", models.TextField(blank=True, verbose_name="备注")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="创建时间")),
            ],
            options={"ordering": ["reader_code", "name"], "verbose_name": "读者", "verbose_name_plural": "读者"},
        ),
        migrations.AddField(
            model_name="book",
            name="ai_summary",
            field=models.TextField(blank=True, default="", verbose_name="AI 推荐摘要"),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="book",
            name="ai_tags",
            field=models.CharField(blank=True, default="", max_length=255, verbose_name="AI 标签"),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="book",
            name="category",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="books", to="library.category", verbose_name="图书分类"),
        ),
        migrations.AddField(
            model_name="borrowrecord",
            name="daily_fine_snapshot",
            field=models.DecimalField(decimal_places=2, default=Decimal("0.00"), max_digits=8, verbose_name="每日罚金快照"),
        ),
        migrations.AddField(
            model_name="borrowrecord",
            name="fine_paid",
            field=models.DecimalField(decimal_places=2, default=Decimal("0.00"), max_digits=8, verbose_name="已缴罚金"),
        ),
        migrations.AddField(
            model_name="borrowrecord",
            name="reader",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="borrow_records", to="library.reader", verbose_name="读者"),
        ),
        migrations.AlterField(
            model_name="borrowrecord",
            name="borrower_name",
            field=models.CharField(blank=True, max_length=80, verbose_name="借阅人"),
        ),
    ]
