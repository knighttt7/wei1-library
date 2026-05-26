from django.db import migrations, models
import django.core.validators
import django.db.models.deletion
import django.utils.timezone


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Book",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=200, verbose_name="书名")),
                ("author", models.CharField(max_length=120, verbose_name="作者")),
                ("isbn", models.CharField(max_length=30, unique=True, verbose_name="ISBN")),
                ("publisher", models.CharField(blank=True, max_length=120, verbose_name="出版社")),
                ("total_quantity", models.PositiveIntegerField(validators=[django.core.validators.MinValueValidator(1)], verbose_name="馆藏总数")),
                ("available_quantity", models.PositiveIntegerField(validators=[django.core.validators.MinValueValidator(0)], verbose_name="可借数量")),
                ("location", models.CharField(blank=True, max_length=120, verbose_name="馆藏位置")),
                ("description", models.TextField(blank=True, verbose_name="图书简介")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="创建时间")),
                ("updated_at", models.DateTimeField(auto_now=True, verbose_name="更新时间")),
            ],
            options={
                "verbose_name": "图书",
                "verbose_name_plural": "图书",
                "ordering": ["title"],
            },
        ),
        migrations.CreateModel(
            name="BorrowRecord",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("borrower_name", models.CharField(max_length=80, verbose_name="借阅人")),
                ("borrower_phone", models.CharField(blank=True, max_length=30, verbose_name="联系电话")),
                ("borrower_email", models.EmailField(blank=True, max_length=254, verbose_name="邮箱")),
                ("borrowed_at", models.DateField(default=django.utils.timezone.localdate, verbose_name="借出日期")),
                ("due_date", models.DateField(verbose_name="应还日期")),
                ("returned_at", models.DateField(blank=True, null=True, verbose_name="归还日期")),
                ("notes", models.TextField(blank=True, verbose_name="备注")),
                ("status", models.CharField(choices=[("borrowed", "借阅中"), ("returned", "已归还")], default="borrowed", max_length=20, verbose_name="状态")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="创建时间")),
                ("book", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="borrow_records", to="library.book", verbose_name="图书")),
            ],
            options={
                "verbose_name": "借阅记录",
                "verbose_name_plural": "借阅记录",
                "ordering": ["status", "-borrowed_at", "-created_at"],
            },
        ),
    ]
