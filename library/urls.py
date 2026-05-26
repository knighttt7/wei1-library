from django.urls import path

from . import views


app_name = "library"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("books/", views.book_list, name="book_list"),
    path("books/add/", views.book_create, name="book_create"),
    path("books/<int:pk>/", views.book_detail, name="book_detail"),
    path("books/<int:pk>/edit/", views.book_update, name="book_update"),
    path("books/<int:pk>/delete/", views.book_delete, name="book_delete"),
    path("books/<int:pk>/borrow/", views.borrow_book, name="borrow_book"),
    path("readers/", views.reader_list, name="reader_list"),
    path("readers/add/", views.reader_create, name="reader_create"),
    path("readers/<int:pk>/", views.reader_detail, name="reader_detail"),
    path("readers/<int:pk>/edit/", views.reader_update, name="reader_update"),
    path("records/", views.record_list, name="record_list"),
    path("records/<int:pk>/return/", views.return_book, name="return_book"),
    path("rules/", views.rule_manage, name="rule_manage"),
    path("ai/", views.ai_assistant, name="ai_assistant"),
]
