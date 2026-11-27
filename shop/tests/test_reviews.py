"""Tarea 4: lo que escribe un cliente es dato no confiable y se escapa al mostrarlo."""
from shop.models import Review
from shop.tests.helpers import ShopTestCase


class ReviewsTests(ShopTestCase):
    def page(self):
        response = self.as_user(None).get(f"/api/products/{self.keyboard.id}/reviews/")
        self.assertEqual(response.status_code, 200)
        return response.content.decode()

    def test_reviews_are_listed_with_their_author(self):
        Review.objects.create(product=self.keyboard, user=self.ana, comment="Muy bueno")
        html = self.page()
        self.assertIn("<b>ana</b>", html)
        self.assertIn("Muy bueno", html)

    def test_script_in_a_comment_is_escaped(self):
        Review.objects.create(product=self.keyboard, user=self.beto, comment="<script>alert(1)</script>")
        html = self.page()
        self.assertNotIn("<script>", html)
        self.assertIn("&lt;script&gt;", html)

    def test_html_attributes_in_a_comment_are_escaped(self):
        Review.objects.create(product=self.keyboard, user=self.beto, comment='<img src=x onerror="alert(1)">')
        html = self.page()
        self.assertNotIn("<img", html)

    def test_username_is_escaped_too(self):
        evil = self.beto.__class__.objects.create_user("<i>beto</i>")
        Review.objects.create(product=self.keyboard, user=evil, comment="hola")
        self.assertNotIn("<i>beto</i>", self.page())

    def test_the_review_is_stored_as_written(self):
        response = self.as_user(self.ana).post(
            f"/api/products/{self.keyboard.id}/reviews/", {"comment": "a < b & c"}, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Review.objects.get().comment, "a < b & c")
        self.assertIn("a &lt; b &amp; c", self.page())

    def test_posting_a_review_requires_login(self):
        response = self.as_user(None).post(f"/api/products/{self.keyboard.id}/reviews/", {"comment": "x"}, format="json")
        self.assertEqual(response.status_code, 401)
