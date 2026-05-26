from django.contrib import admin

from .models import Book, BorrowRecord, Category, LibraryRule, Reader


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "theme_color")
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Reader)
class ReaderAdmin(admin.ModelAdmin):
    list_display = ("reader_code", "name", "department", "status", "max_borrow_limit")
    search_fields = ("reader_code", "name", "phone", "email")
    list_filter = ("status", "department")


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ("title", "author", "category", "isbn", "total_quantity", "available_quantity", "location")
    search_fields = ("title", "author", "isbn", "publisher")
    list_filter = ("category", "publisher")


@admin.register(BorrowRecord)
class BorrowRecordAdmin(admin.ModelAdmin):
    list_display = ("book", "reader", "borrower_display", "borrowed_at", "due_date", "returned_at", "status")
    search_fields = ("borrower_name", "reader__name", "book__title", "borrower_phone")
    list_filter = ("status", "borrowed_at", "due_date")


@admin.register(LibraryRule)
class LibraryRuleAdmin(admin.ModelAdmin):
    list_display = ("name", "max_books_per_reader", "borrow_days", "daily_fine", "updated_at")
