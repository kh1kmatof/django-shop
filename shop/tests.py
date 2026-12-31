from io import BytesIO

from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.test import TestCase
from django.urls import reverse
from PIL import Image

from .models import Order, Product, Profile, StoredFile, Subscriber
from .storage import DatabaseStorage

AJAX = {'X-Requested-With': 'XMLHttpRequest'}


class ShopTestCase(TestCase):
    def setUp(self):
        self.product = Product.objects.create(
            name='Test Phone',
            name_uz='Test Phone',
            name_ru='Тест Телефон',
            name_en='Test Phone',
            category='phone',
            brand='Apple',
            price=10000000,
            stock=5,
            is_popular=True,
        )

    def sign_in(self, email='buyer@example.com', **extra):
        user = User.objects.create_user(email, email, 'pass1234', first_name='Ali', **extra)
        self.client.force_login(user)
        return user

    def url(self, name):
        return reverse(name, args=[self.product.id])


class ShopSmokeTests(ShopTestCase):
    def test_public_pages_load(self):
        for name in ['home', 'products', 'about', 'contact', 'wishlist', 'orders', 'login', 'register']:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)
        self.assertEqual(self.client.get(self.url('product_detail')).status_code, 200)

    def test_newsletter_subscription(self):
        res = self.client.post(reverse('home'), {'email': 'reader@example.com'})
        self.assertEqual(res.status_code, 302)
        self.assertTrue(Subscriber.objects.filter(email='reader@example.com').exists())

    def test_category_counts_on_home(self):
        Product.objects.create(name='Second Phone', name_uz='Second Phone', category='phone', price=1)
        res = self.client.get(reverse('home'))
        counts = {c['slug']: c['count'] for c in res.context['categories_data']}
        self.assertEqual(counts['phone'], 2)
        self.assertEqual(counts['laptop'], 0)


class CartTests(ShopTestCase):
    def test_visitor_cannot_use_the_cart(self):
        for name in ['cart_add', 'cart_update', 'cart_remove']:
            res = self.client.post(self.url(name), {'quantity': 1}, headers=AJAX)
            self.assertEqual(res.status_code, 401, name)
            self.assertTrue(res.json()['login_required'])
        self.assertNotIn('cart', self.client.session)

        for name in ['cart', 'checkout', 'profile']:
            res = self.client.get(reverse(name))
            self.assertRedirects(res, f"/login/?next={reverse(name)}")

    def test_visitor_without_javascript_goes_to_login_and_back(self):
        page = self.url('product_detail')
        res = self.client.post(self.url('cart_add'), {'buy_now': 1}, headers={'Referer': f'http://testserver{page}'})
        self.assertRedirects(res, '/login/?next=%2Fproducts%2F1%2F'.replace('1', str(self.product.id)))
        res = self.client.post(self.url('cart_add'), headers={'Referer': 'https://evil.example/x'})
        self.assertRedirects(res, '/login/')

    def test_quantity_follows_plus_and_minus(self):
        self.sign_in()
        add = self.client.post(self.url('cart_add'), {'quantity': 1}, headers=AJAX).json()
        self.assertEqual(add['cart_count'], 1)

        inc = self.client.post(self.url('cart_update'), {'action': 'inc'}, headers=AJAX).json()
        self.assertEqual(inc['items'][0]['quantity'], 2)
        page = self.client.get(reverse('products')).content.decode()
        self.assertIn('<span data-quantity aria-live="polite">2</span>', page)

        for _ in range(10):
            top = self.client.post(self.url('cart_update'), {'action': 'inc'}, headers=AJAX).json()
        self.assertEqual(top['cart_count'], self.product.stock)

        for _ in range(self.product.stock):
            empty = self.client.post(self.url('cart_update'), {'action': 'dec'}, headers=AJAX).json()
        self.assertEqual(empty['items'], [])

    def test_buy_now_does_not_add_a_second_item(self):
        self.sign_in()
        for _ in range(2):
            res = self.client.post(self.url('cart_add'), {'buy_now': 1})
            self.assertRedirects(res, reverse('checkout'))
        self.assertEqual(self.client.session['cart'], {str(self.product.id): 1})

    def test_checkout_creates_order_and_remembers_address(self):
        user = self.sign_in()
        self.client.post(self.url('cart_add'), {'quantity': 2})
        self.assertEqual(self.client.get(reverse('cart')).status_code, 200)
        self.client.post(reverse('checkout'), {
            'full_name': 'Ali Valiyev', 'phone': '+998901234567', 'city': 'Buxoro', 'address': 'Navoiy 1',
        })
        order = Order.objects.get(user=user)
        self.assertEqual(order.total_price, 20000000)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 3)
        self.assertEqual(user.profile.address, 'Navoiy 1')
        self.assertEqual(self.client.session['cart'], {})


class AccountTests(ShopTestCase):
    def test_register_returns_to_the_page_the_visitor_came_from(self):
        page = self.url('product_detail')
        form = {'name': 'Ali Valiyev', 'email': 'ali@example.com', 'password': 'pass1234', 'confirm_password': 'x'}
        res = self.client.post(reverse('register'), {**form, 'next': page})
        self.assertIn('next=', res.url)
        res = self.client.post(reverse('register'), {**form, 'confirm_password': 'pass1234', 'next': page})
        self.assertRedirects(res, page)

    def test_login_ignores_foreign_next(self):
        User.objects.create_user('a@example.com', 'a@example.com', 'pass1234')
        res = self.client.post(reverse('login'), {
            'email': 'a@example.com', 'password': 'pass1234', 'next': 'https://evil.example/',
        })
        self.assertRedirects(res, reverse('home'))

    def test_profile_can_be_edited(self):
        user = self.sign_in()
        self.assertEqual(self.client.get(reverse('profile')).status_code, 200)
        self.client.post(reverse('profile'), {
            'first_name': 'Vali', 'last_name': 'Aliyev', 'email': 'new@example.com',
            'phone': '+998901112233', 'city': 'Samarqand', 'address': 'Registon 5',
        })
        user.refresh_from_db()
        self.assertEqual((user.first_name, user.email, user.username), ('Vali', 'new@example.com', 'new@example.com'))
        self.assertEqual(Profile.objects.get(user=user).city, 'Samarqand')

    def test_profile_rejects_email_of_another_account(self):
        User.objects.create_user('taken@example.com', 'taken@example.com', 'pass1234')
        user = self.sign_in()
        self.client.post(reverse('profile'), {'first_name': 'Ali', 'email': 'Taken@example.com'})
        user.refresh_from_db()
        self.assertEqual(user.email, 'buyer@example.com')

    def test_password_change_needs_the_current_one(self):
        user = self.sign_in()
        form = {'action': 'password', 'new_password': 'fresh123', 'confirm_password': 'fresh123'}
        self.client.post(reverse('profile'), {**form, 'current_password': 'wrong'})
        user.refresh_from_db()
        self.assertTrue(user.check_password('pass1234'))
        self.client.post(reverse('profile'), {**form, 'current_password': 'pass1234'})
        user.refresh_from_db()
        self.assertTrue(user.check_password('fresh123'))
        self.assertEqual(self.client.get(reverse('profile')).status_code, 200)


class DatabaseStorageTests(TestCase):
    def test_upload_is_served_back_and_seeded_photos_stay_static(self):
        buffer = BytesIO()
        Image.new('RGB', (4, 4), 'red').save(buffer, 'PNG')
        storage = DatabaseStorage()
        name = storage.save('products/photo.PNG', ContentFile(buffer.getvalue()))
        res = self.client.get(storage.url(name))
        self.assertEqual(res.content, buffer.getvalue())
        self.assertEqual(res['Content-Type'], 'image/png')
        self.assertEqual(storage.url('products/iphone18.webp'), '/static/media/products/iphone18.webp')
        storage.delete(name)
        self.assertFalse(StoredFile.objects.exists())
        self.assertEqual(self.client.get('/uploads/none.png').status_code, 404)
