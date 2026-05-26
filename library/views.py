from django.contrib import messages
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import (
    AIRecommendationForm,
    AIBookMetaForm,
    BookForm,
    BorrowForm,
    LibraryRuleForm,
    ReaderForm,
)
from .models import Book, BorrowRecord, Category, LibraryRule, Reader
from .services.deepseek import DeepSeekServiceError, generate_book_metadata, recommend_books


def dashboard(request):
    today = timezone.localdate()
    books = Book.objects.select_related("category")
    records = BorrowRecord.objects.select_related("book", "reader")
    readers = Reader.objects.all()
    rule = LibraryRule.current()

    featured_book = books.order_by("-available_quantity", "title").first()
    highlight_books = books.order_by("-created_at")[:4]
    category_cards = Category.objects.annotate(book_total=Count("books")).order_by("-book_total", "name")[:6]
    ai_form = AIRecommendationForm(request.POST or None)
    ai_result = None

    if request.method == "POST" and request.POST.get("action") == "ai_recommend" and ai_form.is_valid():
        try:
            ai_result = recommend_books(ai_form.cleaned_data["prompt"], books[:20])
        except DeepSeekServiceError as exc:
            messages.error(request, str(exc))

    context = {
        "book_count": books.count(),
        "available_count": books.aggregate(total=Count("id", filter=Q(available_quantity__gt=0)))["total"] or 0,
        "borrowed_count": records.filter(status=BorrowRecord.STATUS_BORROWED).count(),
        "overdue_count": records.filter(status=BorrowRecord.STATUS_BORROWED, due_date__lt=today).count(),
        "reader_count": readers.count(),
        "outstanding_fine": records.aggregate(total=Sum("fine_paid"))["total"] or 0,
        "recent_records": records.order_by("-created_at")[:5],
        "featured_book": featured_book,
        "highlight_books": highlight_books,
        "category_cards": category_cards,
        "rule": rule,
        "ai_form": ai_form,
        "ai_result": ai_result,
    }
    return render(request, "library/dashboard.html", context)


def book_list(request):
    query = request.GET.get("q", "").strip()
    status = request.GET.get("status", "").strip()
    category_slug = request.GET.get("category", "").strip()
    books = Book.objects.select_related("category").all()

    if query:
        books = books.filter(
            Q(title__icontains=query)
            | Q(author__icontains=query)
            | Q(isbn__icontains=query)
            | Q(publisher__icontains=query)
            | Q(ai_tags__icontains=query)
        )

    if status == "available":
        books = books.filter(available_quantity__gt=0)
    elif status == "unavailable":
        books = books.filter(available_quantity=0)

    if category_slug:
        books = books.filter(category__slug=category_slug)

    context = {
        "books": books,
        "query": query,
        "status": status,
        "category_slug": category_slug,
        "categories": Category.objects.annotate(book_total=Count("books")).order_by("name"),
        "book_total": books.count(),
        "available_total": books.filter(available_quantity__gt=0).count(),
    }
    return render(request, "library/book_list.html", context)


def book_detail(request, pk):
    book = get_object_or_404(Book.objects.select_related("category"), pk=pk)
    related_books = Book.objects.select_related("category").filter(category=book.category).exclude(pk=book.pk)[:4]
    borrow_history = book.borrow_records.select_related("reader").order_by("-borrowed_at")[:8]
    return render(
        request,
        "library/book_detail.html",
        {
            "book": book,
            "related_books": related_books,
            "borrow_history": borrow_history,
        },
    )


def book_create(request):
    generated_meta = None
    if request.method == "POST":
        if request.POST.get("action") == "generate_ai_meta":
            ai_form = AIBookMetaForm(request.POST)
            form = BookForm(request.POST)
            if ai_form.is_valid():
                category = ai_form.cleaned_data.get("category")
                try:
                    generated_meta = generate_book_metadata(
                        title=ai_form.cleaned_data["title"],
                        author=ai_form.cleaned_data["author"],
                        category_name=category.name if category else "",
                        description=ai_form.cleaned_data["description"],
                    )
                    mutable = request.POST.copy()
                    mutable["ai_summary"] = generated_meta.get("summary", "")
                    mutable["ai_tags"] = ", ".join(generated_meta.get("tags", []))
                    mutable["description"] = ai_form.cleaned_data["description"] or generated_meta.get("summary", "")
                    form = BookForm(mutable)
                    messages.success(request, "AI 已生成推荐摘要和标签，你可以检查后再保存。")
                except DeepSeekServiceError as exc:
                    messages.error(request, str(exc))
            else:
                messages.error(request, "请先填写书名和作者，再生成 AI 文案。")
        else:
            form = BookForm(request.POST)
            if form.is_valid():
                form.save()
                messages.success(request, "图书新增成功。")
                return redirect("library:book_list")
    else:
        form = BookForm()
        ai_form = AIBookMetaForm()

    if request.method != "POST" or request.POST.get("action") != "generate_ai_meta":
        ai_form = AIBookMetaForm(initial={"title": form["title"].value(), "author": form["author"].value()})

    return render(
        request,
        "library/book_form.html",
        {"form": form, "page_title": "新增图书", "ai_form": ai_form, "generated_meta": generated_meta},
    )


def book_update(request, pk):
    book = get_object_or_404(Book, pk=pk)
    generated_meta = None
    if request.method == "POST":
        if request.POST.get("action") == "generate_ai_meta":
            ai_form = AIBookMetaForm(request.POST)
            form = BookForm(request.POST, instance=book)
            if ai_form.is_valid():
                category = ai_form.cleaned_data.get("category")
                try:
                    generated_meta = generate_book_metadata(
                        title=ai_form.cleaned_data["title"],
                        author=ai_form.cleaned_data["author"],
                        category_name=category.name if category else "",
                        description=ai_form.cleaned_data["description"],
                    )
                    mutable = request.POST.copy()
                    mutable["ai_summary"] = generated_meta.get("summary", "")
                    mutable["ai_tags"] = ", ".join(generated_meta.get("tags", []))
                    if not mutable.get("description"):
                        mutable["description"] = generated_meta.get("summary", "")
                    form = BookForm(mutable, instance=book)
                    messages.success(request, "AI 已更新这本书的推荐摘要和标签。")
                except DeepSeekServiceError as exc:
                    messages.error(request, str(exc))
        else:
            form = BookForm(request.POST, instance=book)
            if form.is_valid():
                form.save()
                messages.success(request, "图书信息已更新。")
                return redirect("library:book_detail", pk=book.pk)
    else:
        form = BookForm(instance=book)
        ai_form = AIBookMetaForm(
            initial={
                "title": book.title,
                "author": book.author,
                "category": book.category,
                "description": book.description,
            }
        )

    if request.method != "POST" or request.POST.get("action") != "generate_ai_meta":
        ai_form = AIBookMetaForm(
            initial={
                "title": form["title"].value(),
                "author": form["author"].value(),
                "category": form["category"].value(),
                "description": form["description"].value(),
            }
        )

    return render(
        request,
        "library/book_form.html",
        {"form": form, "page_title": f"编辑图书：{book.title}", "ai_form": ai_form, "generated_meta": generated_meta},
    )


def book_delete(request, pk):
    book = get_object_or_404(Book, pk=pk)
    if request.method == "POST":
        book.delete()
        messages.success(request, "图书已删除。")
        return redirect("library:book_list")
    return render(request, "library/book_delete.html", {"book": book})


def reader_list(request):
    query = request.GET.get("q", "").strip()
    readers = Reader.objects.all()
    if query:
        readers = readers.filter(
            Q(name__icontains=query)
            | Q(reader_code__icontains=query)
            | Q(phone__icontains=query)
            | Q(department__icontains=query)
        )
    return render(request, "library/reader_list.html", {"readers": readers, "query": query})


def reader_detail(request, pk):
    reader = get_object_or_404(Reader, pk=pk)
    active_records = reader.borrow_records.select_related("book").filter(status=BorrowRecord.STATUS_BORROWED)
    history_records = reader.borrow_records.select_related("book").order_by("-borrowed_at")[:10]
    rule = LibraryRule.current()
    return render(
        request,
        "library/reader_detail.html",
        {
            "reader": reader,
            "active_records": active_records,
            "history_records": history_records,
            "rule": rule,
        },
    )


def reader_create(request):
    if request.method == "POST":
        form = ReaderForm(request.POST)
        if form.is_valid():
            reader = form.save()
            messages.success(request, "读者已创建。")
            return redirect("library:reader_detail", pk=reader.pk)
    else:
        form = ReaderForm()
    return render(request, "library/reader_form.html", {"form": form, "page_title": "新增读者"})


def reader_update(request, pk):
    reader = get_object_or_404(Reader, pk=pk)
    if request.method == "POST":
        form = ReaderForm(request.POST, instance=reader)
        if form.is_valid():
            form.save()
            messages.success(request, "读者信息已更新。")
            return redirect("library:reader_detail", pk=reader.pk)
    else:
        form = ReaderForm(instance=reader)
    return render(request, "library/reader_form.html", {"form": form, "page_title": f"编辑读者：{reader.name}"})


def borrow_book(request, pk):
    book = get_object_or_404(Book.objects.select_related("category"), pk=pk)
    rule = LibraryRule.current()
    if request.method == "POST":
        form = BorrowForm(request.POST, book=book, rule=rule)
        if form.is_valid():
            record = form.save(commit=False)
            record.book = book
            record.status = BorrowRecord.STATUS_BORROWED
            record.daily_fine_snapshot = rule.daily_fine
            record.save()
            book.available_quantity -= 1
            book.save(update_fields=["available_quantity", "updated_at"])
            messages.success(request, f"《{book.title}》借阅成功。")
            return redirect("library:record_list")
    else:
        form = BorrowForm(book=book, rule=rule)

    return render(request, "library/borrow_form.html", {"form": form, "book": book, "rule": rule})


def record_list(request):
    status = request.GET.get("status", "").strip()
    query = request.GET.get("q", "").strip()
    today = timezone.localdate()
    records = BorrowRecord.objects.select_related("book", "reader")

    if status in {BorrowRecord.STATUS_BORROWED, BorrowRecord.STATUS_RETURNED}:
        records = records.filter(status=status)
    elif status == "overdue":
        records = records.filter(status=BorrowRecord.STATUS_BORROWED, due_date__lt=today)

    if query:
        records = records.filter(
            Q(borrower_name__icontains=query)
            | Q(reader__name__icontains=query)
            | Q(book__title__icontains=query)
            | Q(borrower_phone__icontains=query)
        )

    return render(
        request,
        "library/record_list.html",
        {
            "records": records,
            "status": status,
            "query": query,
            "today": today,
        },
    )


def return_book(request, pk):
    record = get_object_or_404(BorrowRecord.objects.select_related("book"), pk=pk)
    if record.status == BorrowRecord.STATUS_RETURNED:
        messages.info(request, "这条记录已经归还，无需重复操作。")
        return redirect("library:record_list")

    if request.method == "POST":
        record.status = BorrowRecord.STATUS_RETURNED
        record.returned_at = timezone.localdate()
        record.save(update_fields=["status", "returned_at"])
        record.book.available_quantity += 1
        record.book.save(update_fields=["available_quantity", "updated_at"])
        messages.success(request, f"《{record.book.title}》已归还入库。当前应缴罚金：¥{record.unpaid_fine}。")
        return redirect("library:record_list")

    return render(request, "library/return_confirm.html", {"record": record})


def rule_manage(request):
    rule = LibraryRule.current()
    if request.method == "POST":
        form = LibraryRuleForm(request.POST, instance=rule)
        if form.is_valid():
            form.save()
            messages.success(request, "借阅规则已更新。")
            return redirect("library:rule_manage")
    else:
        form = LibraryRuleForm(instance=rule)
    return render(request, "library/rule_form.html", {"form": form, "rule": rule})


def ai_assistant(request):
    recommendation_form = AIRecommendationForm(prefix="recommend")
    meta_form = AIBookMetaForm(prefix="meta")
    recommendation_result = None
    meta_result = None

    if request.method == "POST":
        if request.POST.get("action") == "recommend":
            recommendation_form = AIRecommendationForm(request.POST, prefix="recommend")
            if recommendation_form.is_valid():
                try:
                    recommendation_result = recommend_books(recommendation_form.cleaned_data["prompt"], Book.objects.all()[:24])
                except DeepSeekServiceError as exc:
                    messages.error(request, str(exc))
        elif request.POST.get("action") == "meta":
            meta_form = AIBookMetaForm(request.POST, prefix="meta")
            if meta_form.is_valid():
                category = meta_form.cleaned_data.get("category")
                try:
                    meta_result = generate_book_metadata(
                        title=meta_form.cleaned_data["title"],
                        author=meta_form.cleaned_data["author"],
                        category_name=category.name if category else "",
                        description=meta_form.cleaned_data["description"],
                    )
                except DeepSeekServiceError as exc:
                    messages.error(request, str(exc))

    return render(
        request,
        "library/ai_assistant.html",
        {
            "recommendation_form": recommendation_form,
            "meta_form": meta_form,
            "recommendation_result": recommendation_result,
            "meta_result": meta_result,
        },
    )
