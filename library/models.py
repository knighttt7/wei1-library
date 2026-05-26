from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone
from django.utils.text import slugify


class Category(models.Model):
    name = models.CharField("分类名称", max_length=80, unique=True)
    slug = models.SlugField("分类标识", max_length=100, unique=True, blank=True)
    description = models.TextField("分类说明", blank=True)
    theme_color = models.CharField("主题色", max_length=20, blank=True, default="#8f4e28")

    class Meta:
        ordering = ["name"]
        verbose_name = "图书分类"
        verbose_name_plural = "图书分类"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name) or f"category-{self.pk or 'new'}"
        super().save(*args, **kwargs)


class Reader(models.Model):
    STATUS_ACTIVE = "active"
    STATUS_SUSPENDED = "suspended"
    STATUS_CHOICES = [
        (STATUS_ACTIVE, "正常"),
        (STATUS_SUSPENDED, "已暂停"),
    ]

    name = models.CharField("读者姓名", max_length=80)
    reader_code = models.CharField("读者编号", max_length=30, unique=True)
    phone = models.CharField("联系电话", max_length=30, blank=True)
    email = models.EmailField("邮箱", blank=True)
    department = models.CharField("所属部门/班级", max_length=100, blank=True)
    status = models.CharField("状态", max_length=20, choices=STATUS_CHOICES, default=STATUS_ACTIVE)
    max_borrow_limit = models.PositiveIntegerField(
        "个人借阅上限",
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        help_text="留空时自动使用系统借阅规则。",
    )
    notes = models.TextField("备注", blank=True)
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    class Meta:
        ordering = ["reader_code", "name"]
        verbose_name = "读者"
        verbose_name_plural = "读者"

    def __str__(self):
        return f"{self.reader_code} - {self.name}"

    @property
    def active_borrow_count(self):
        return self.borrow_records.filter(status=BorrowRecord.STATUS_BORROWED).count()


class LibraryRule(models.Model):
    name = models.CharField("规则名称", max_length=80, default="默认规则")
    max_books_per_reader = models.PositiveIntegerField("每位读者最多可借", default=3)
    borrow_days = models.PositiveIntegerField("默认借阅天数", default=14)
    daily_fine = models.DecimalField("逾期每日罚金", max_digits=8, decimal_places=2, default=Decimal("0.50"))
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        verbose_name = "借阅规则"
        verbose_name_plural = "借阅规则"

    def __str__(self):
        return self.name

    @classmethod
    def current(cls):
        rule = cls.objects.order_by("id").first()
        if rule:
            return rule
        return cls.objects.create()


class Book(models.Model):
    title = models.CharField("书名", max_length=200)
    author = models.CharField("作者", max_length=120)
    isbn = models.CharField("ISBN", max_length=30, unique=True)
    publisher = models.CharField("出版社", max_length=120, blank=True)
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        related_name="books",
        null=True,
        blank=True,
        verbose_name="图书分类",
    )
    cover_url = models.URLField("封面图片链接", blank=True)
    total_quantity = models.PositiveIntegerField("馆藏总数", validators=[MinValueValidator(1)])
    available_quantity = models.PositiveIntegerField("可借数量", validators=[MinValueValidator(0)])
    location = models.CharField("馆藏位置", max_length=120, blank=True)
    description = models.TextField("图书简介", blank=True)
    ai_summary = models.TextField("AI 推荐摘要", blank=True)
    ai_tags = models.CharField("AI 标签", max_length=255, blank=True)
    created_at = models.DateTimeField("创建时间", auto_now_add=True)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        ordering = ["title"]
        verbose_name = "图书"
        verbose_name_plural = "图书"

    def __str__(self):
        return f"{self.title} - {self.author}"

    @property
    def is_available(self):
        return self.available_quantity > 0

    @property
    def tag_list(self):
        return [item.strip() for item in self.ai_tags.split(",") if item.strip()]


class BorrowRecord(models.Model):
    STATUS_BORROWED = "borrowed"
    STATUS_RETURNED = "returned"
    STATUS_CHOICES = [
        (STATUS_BORROWED, "借阅中"),
        (STATUS_RETURNED, "已归还"),
    ]

    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="borrow_records", verbose_name="图书")
    reader = models.ForeignKey(
        Reader,
        on_delete=models.SET_NULL,
        related_name="borrow_records",
        null=True,
        blank=True,
        verbose_name="读者",
    )
    borrower_name = models.CharField("借阅人", max_length=80, blank=True)
    borrower_phone = models.CharField("联系电话", max_length=30, blank=True)
    borrower_email = models.EmailField("邮箱", blank=True)
    borrowed_at = models.DateField("借出日期", default=timezone.localdate)
    due_date = models.DateField("应还日期")
    returned_at = models.DateField("归还日期", null=True, blank=True)
    notes = models.TextField("备注", blank=True)
    status = models.CharField("状态", max_length=20, choices=STATUS_CHOICES, default=STATUS_BORROWED)
    daily_fine_snapshot = models.DecimalField("每日罚金快照", max_digits=8, decimal_places=2, default=Decimal("0.00"))
    fine_paid = models.DecimalField("已缴罚金", max_digits=8, decimal_places=2, default=Decimal("0.00"))
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    class Meta:
        ordering = ["status", "-borrowed_at", "-created_at"]
        verbose_name = "借阅记录"
        verbose_name_plural = "借阅记录"

    def __str__(self):
        return f"{self.borrower_display} - {self.book.title}"

    @property
    def borrower_display(self):
        if self.reader_id:
            return self.reader.name
        return self.borrower_name or "未命名读者"

    @property
    def is_overdue(self):
        return self.status == self.STATUS_BORROWED and self.due_date < timezone.localdate()

    @property
    def overdue_days(self):
        if self.status == self.STATUS_RETURNED and self.returned_at:
            end_date = self.returned_at
        else:
            end_date = timezone.localdate()
        days = (end_date - self.due_date).days
        return max(days, 0)

    @property
    def fine_amount(self):
        return self.daily_fine_snapshot * self.overdue_days

    @property
    def unpaid_fine(self):
        remaining = self.fine_amount - self.fine_paid
        return remaining if remaining > 0 else Decimal("0.00")
