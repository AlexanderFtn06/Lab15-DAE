from django.urls import path

from shop.impl import load
from shop.views import MeView, ReviewsView

catalog = load("catalog")
orders = load("orders")

urlpatterns = [
    path("me/", MeView.as_view()),
    path("products/", catalog.ProductListCreateView.as_view()),
    path("products/<int:pk>/reviews/", ReviewsView.as_view()),
    path("orders/", orders.OrderListCreateView.as_view()),
    path("orders/<int:pk>/", orders.OrderDetailView.as_view()),
]
