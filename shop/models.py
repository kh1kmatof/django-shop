from decimal import Decimal
from django.contrib.auth.models import User
from django.db import models
from django.utils.translation import gettext_lazy as _


class Product(models.Model):
    CATEGORY_CHOICES = [
        ('phone', _('Smartfonlar')),
        ('laptop', _('Noutbuklar')),
        ('watch', _('Aqlli soatlar')),
        ('audio', _('Audio')),
        ('accessory', _('Aksessuarlar')),
    ]

    name = models.CharField(max_length=150, verbose_name="Nomi")
    category = models.CharField(
        max_length=20,
        choices=CATEGORY_CHOICES,
        default='phone',
        verbose_name="Kategoriya",
    )
    brand = models.CharField(max_length=80, blank=True, default='', verbose_name="Brend")
    description = models.TextField(blank=True, verbose_name="Tavsif")
    specs = models.TextField(
        blank=True,
        default='',
        verbose_name="Texnik xususiyatlar (har qatorda: Nomi: Qiymati)",
    )
    price = models.IntegerField(default=0, verbose_name="Narxi (so‘m)")
    old_price = models.IntegerField(default=0, verbose_name="Eski narxi (so‘m)")
    stock = models.PositiveIntegerField(default=15, verbose_name="Ombordagi soni")
    rating = models.DecimalField(
        max_digits=3,
        decimal_places=1,
        default=Decimal('4.8'),
        verbose_name="Reyting",
    )
    badge = models.CharField(max_length=40, blank=True, default='', verbose_name="Yorliq")
    image = models.ImageField(upload_to='products/', blank=True, null=True, verbose_name="Rasm")
    is_popular = models.BooleanField(default=False, verbose_name="Ommabop")
    views_count = models.PositiveIntegerField(default=0, verbose_name="Ko‘rishlar soni")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Mahsulot"
        verbose_name_plural = "Mahsulotlar"
        ordering = ['-created_at']

    def formatted_price(self):
        return f"{self.price:,}".replace(",", " ")

    def formatted_old_price(self):
        if self.old_price and self.old_price > self.price:
            return f"{self.old_price:,}".replace(",", " ")
        return ""

    def discount_percent(self):
        if self.old_price and self.old_price > self.price:
            return int(round(((self.old_price - self.price) / self.old_price) * 100))
        return 0

    def monthly_price(self):
        monthly = int(round(self.price / 12))
        return f"{monthly:,}".replace(",", " ")

    def specs_list(self):
        rows = []
        for line in (self.specs or '').splitlines():
            line = line.strip()
            if ':' in line:
                k, v = line.split(':', 1)
                rows.append((k.strip(), v.strip()))
        return rows

    def __str__(self):
        return self.name


class Order(models.Model):
    STATUS_CHOICES = [
        ('new', _('Yangi')),
        ('processing', _('Jarayonda')),
        ('shipped', _("Yo'lda")),
        ('delivered', _('Yetkazildi')),
        ('cancelled', _('Bekor qilindi')),
    ]

    PAYMENT_CHOICES = [
        ('card', _('Karta orqali (Uzcard / Humo / Visa)')),
        ('cash', _('Yetkazilganda naqd pul')),
        ('installment', _("Muddatli to'lov (12 oy)")),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='orders',
        verbose_name="Foydalanuvchi",
    )
    full_name = models.CharField(max_length=150, verbose_name="F.I.O")
    phone = models.CharField(max_length=40, verbose_name="Telefon")
    email = models.EmailField(blank=True, default='', verbose_name="Email")
    city = models.CharField(max_length=80, default='Toshkent', verbose_name="Shahar")
    address = models.CharField(max_length=255, verbose_name="Manzil")
    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_CHOICES,
        default='card',
        verbose_name="To‘lov turi",
    )
    comment = models.TextField(blank=True, default='', verbose_name="Izoh")
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='new',
        verbose_name="Holati",
    )
    total_price = models.IntegerField(default=0, verbose_name="Umumiy summa")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Buyurtma vaqti")

    class Meta:
        verbose_name = "Buyurtma"
        verbose_name_plural = "Buyurtmalar"
        ordering = ['-created_at']

    def formatted_total(self):
        return f"{self.total_price:,}".replace(",", " ")

    def __str__(self):
        return f"#{self.id} — {self.full_name}"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='order_items',
    )
    product_name = models.CharField(max_length=150)
    price = models.IntegerField(default=0)
    quantity = models.PositiveIntegerField(default=1)

    class Meta:
        verbose_name = "Buyurtma mahsuloti"
        verbose_name_plural = "Buyurtma mahsulotlari"

    def subtotal(self):
        return self.price * self.quantity

    def formatted_subtotal(self):
        return f"{self.subtotal():,}".replace(",", " ")

    def __str__(self):
        return f"{self.product_name} x {self.quantity}"


class Review(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    author_name = models.CharField(max_length=120, verbose_name="Muallif")
    rating = models.PositiveSmallIntegerField(default=5, verbose_name="Baho (1-5)")
    comment = models.TextField(verbose_name="Sharh")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Sharh"
        verbose_name_plural = "Sharhlar"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.author_name} ({self.rating}★) — {self.product.name}"


class Wishlist(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='wishlist_items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='wishlisted_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'product')
        verbose_name = "Saralangan"
        verbose_name_plural = "Saralanganlar"

    def __str__(self):
        return f"{self.user.username} -> {self.product.name}"


class Subscriber(models.Model):
    email = models.EmailField(unique=True, verbose_name="Email manzil")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Obuna vaqti")

    class Meta:
        verbose_name = "Obunachi"
        verbose_name_plural = "Obunachilar"
        ordering = ['-created_at']

    def __str__(self):
        return self.email


class ContactInfo(models.Model):
    email = models.EmailField(verbose_name="Email")
    phone = models.CharField(max_length=30, verbose_name="Telefon")
    address = models.CharField(max_length=200, verbose_name="Manzil")

    class Meta:
        verbose_name = "Aloqa ma’lumoti"
        verbose_name_plural = "Aloqa ma’lumotlari"

    def __str__(self):
        return self.phone


class Contact(models.Model):
    name = models.CharField(max_length=120, verbose_name="Ism")
    email = models.EmailField(verbose_name="Email")
    subject = models.CharField(max_length=200, blank=True, verbose_name="Mavzu")
    message = models.TextField(verbose_name="Xabar")
    is_read = models.BooleanField(default=False, verbose_name="O‘qilgan")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Yuborilgan vaqt")

    class Meta:
        verbose_name = "Xabar"
        verbose_name_plural = "Xabarlar"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} — {self.subject or 'Mavzusiz'}"


class ActivityLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=200)
    category = models.CharField(max_length=30, default='system')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Faollik"
        verbose_name_plural = "Faolliklar"
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        # Actions include text typed by visitors; Postgres rejects anything over the limit.
        self.action = self.action[:200]
        super().save(*args, **kwargs)

    def __str__(self):
        return self.action


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    phone = models.CharField(max_length=40, blank=True, default='', verbose_name="Telefon")
    city = models.CharField(max_length=80, blank=True, default='', verbose_name="Shahar")
    address = models.CharField(max_length=255, blank=True, default='', verbose_name="Manzil")

    class Meta:
        verbose_name = "Profil"
        verbose_name_plural = "Profillar"

    def __str__(self):
        return self.user.username


class StoredFile(models.Model):
    """An uploaded image, used only where the disk is read-only (see storage.py)."""
    name = models.CharField(max_length=255, unique=True)
    content = models.BinaryField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Yuklangan fayl"
        verbose_name_plural = "Yuklangan fayllar"

    def __str__(self):
        return self.name
