from datetime import timedelta

from django import forms
from django.utils import timezone

from .models import Book, BorrowRecord, Category, LibraryRule, Reader


class DateInput(forms.DateInput):
    input_type = "date"


class BookForm(forms.ModelForm):
    class Meta:
        model = Book
        fields = [
            "title",
            "author",
            "isbn",
            "publisher",
            "category",
            "cover_url",
            "total_quantity",
            "available_quantity",
            "location",
            "description",
            "ai_summary",
            "ai_tags",
        ]
        widgets = {
            "cover_url": forms.URLInput(attrs={"placeholder": "https://example.com/book-cover.jpg"}),
            "description": forms.Textarea(attrs={"rows": 4}),
            "ai_summary": forms.Textarea(attrs={"rows": 4}),
        }

    def clean(self):
        cleaned_data = super().clean()
        total_quantity = cleaned_data.get("total_quantity")
        available_quantity = cleaned_data.get("available_quantity")

        if total_quantity is not None and available_quantity is not None and available_quantity > total_quantity:
            self.add_error("available_quantity", "可借数量不能大于馆藏总数。")
        return cleaned_data


class ReaderForm(forms.ModelForm):
    class Meta:
        model = Reader
        fields = [
            "name",
            "reader_code",
            "phone",
            "email",
            "department",
            "status",
            "max_borrow_limit",
            "notes",
        ]
        widgets = {
            "notes": forms.Textarea(attrs={"rows": 3}),
        }


class BorrowForm(forms.ModelForm):
    class Meta:
        model = BorrowRecord
        fields = [
            "reader",
            "borrower_name",
            "borrower_phone",
            "borrower_email",
            "borrowed_at",
            "due_date",
            "notes",
        ]
        widgets = {
            "borrowed_at": DateInput(),
            "due_date": DateInput(),
            "notes": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        self.book = kwargs.pop("book", None)
        self.rule = kwargs.pop("rule", None) or LibraryRule.current()
        super().__init__(*args, **kwargs)
        today = timezone.localdate()
        self.fields["reader"].queryset = Reader.objects.filter(status=Reader.STATUS_ACTIVE)
        self.fields["borrowed_at"].initial = today
        self.fields["due_date"].initial = today + timedelta(days=self.rule.borrow_days)

    def clean(self):
        cleaned_data = super().clean()
        borrowed_at = cleaned_data.get("borrowed_at")
        due_date = cleaned_data.get("due_date")
        reader = cleaned_data.get("reader")

        if self.book and self.book.available_quantity <= 0:
            raise forms.ValidationError("这本书当前没有可借库存。")

        if borrowed_at and due_date and due_date < borrowed_at:
            self.add_error("due_date", "应还日期不能早于借出日期。")

        if reader:
            limit = reader.max_borrow_limit or self.rule.max_books_per_reader
            active_count = reader.borrow_records.filter(status=BorrowRecord.STATUS_BORROWED).count()
            if active_count >= limit:
                raise forms.ValidationError(f"该读者当前已达到借阅上限 {limit} 本。")
            cleaned_data["borrower_name"] = reader.name
            cleaned_data["borrower_phone"] = reader.phone
            cleaned_data["borrower_email"] = reader.email

        return cleaned_data


class LibraryRuleForm(forms.ModelForm):
    class Meta:
        model = LibraryRule
        fields = ["name", "max_books_per_reader", "borrow_days", "daily_fine"]


class AIRecommendationForm(forms.Form):
    prompt = forms.CharField(
        label="推荐需求",
        widget=forms.Textarea(attrs={"rows": 4, "placeholder": "例如：推荐 3 本适合大学生阅读的科幻或成长类图书"}),
    )


class AIBookMetaForm(forms.Form):
    title = forms.CharField(label="书名", max_length=200)
    author = forms.CharField(label="作者", max_length=120)
    category = forms.ModelChoiceField(label="分类", queryset=Category.objects.all(), required=False)
    description = forms.CharField(
        label="现有简介",
        required=False,
        widget=forms.Textarea(attrs={"rows": 4, "placeholder": "可选：输入已有简介，让 AI 帮你润色"}),
    )
