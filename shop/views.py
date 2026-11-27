"""Vistas compartidas (no se tocan): la identidad y las reseñas. Lo demás vive en cada fuente."""
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from shop.impl import load
from shop.models import Product, Review


class MeView(APIView):
    """Quién soy según el token: sirve para comprobar que el token viaja bien."""

    def get(self, request):
        return Response({"username": request.user.username, "is_staff": request.user.is_staff})


class ReviewsView(APIView):
    """GET: fragmento HTML con las reseñas (público). POST: dejar una reseña (con sesión)."""

    def get_permissions(self):
        if self.request.method in permissions.SAFE_METHODS:
            return [permissions.AllowAny()]
        return [permissions.IsAuthenticated()]

    def get(self, request, pk):
        product = get_object_or_404(Product, pk=pk, is_active=True)
        reviews = product.reviews.select_related("user").order_by("id")
        html = load("reviews").render_reviews(reviews)
        return HttpResponse(html, content_type="text/html; charset=utf-8")

    def post(self, request, pk):
        product = get_object_or_404(Product, pk=pk, is_active=True)
        comment = str(request.data.get("comment", "")).strip()
        if not comment:
            return Response({"comment": "obligatorio"}, status=400)
        # Se guarda tal cual lo escribió la persona: el escapado se hace al MOSTRAR, no al guardar.
        Review.objects.create(product=product, user=request.user, comment=comment)
        return Response({"ok": True}, status=201)
