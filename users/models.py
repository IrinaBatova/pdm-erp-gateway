from typing import Any

from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models


# Кастомный менеджер пользователей, который заменяет стандартный UserManager
# и позволяет создавать пользователей и суперпользователей по email без поля username
class CustomUserManager(UserManager["User"]):
    """Менеджер кастомного пользователя с авторизацией по email."""

    # Метод создания обычного пользователя
    def create_user(
        self,
        email: str | None = None,
        password: str | None = None,
        **extra_fields: Any,
    ) -> "User":

        # Проверяем, что email передан (без него регистрация невозможна)
        if not email:
            raise ValueError("Электронная почта должна быть указана")
        # Приводим доменную часть почты к нижнему регистру (например, @Mail.RU -> @mail.ru)
        email = self.normalize_email(email)
        # Создаём объект пользователя в памяти (пока без сохранения в базу данных)
        user = self.model(email=email, **extra_fields)
        # Хешируем пароль с помощью встроенных алгоритмов безопасности Django
        user.set_password(password)
        # Сохраняем нового пользователя в базу данных
        user.save(using=self._db)
        return user

    # Метод создания суперпользователя (через команду createsuperuser)
    def create_superuser(
        self,
        email: str | None = None,
        password: str | None = None,
        **extra_fields: Any,
    ) -> "User":

        # Устанавливаем обязательные флаги прав администратора и суперпользователя по умолчанию
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)

        # Защита от случайного создания суперпользователя с выключенными правами доступа
        if extra_fields.get("is_staff") is not True:
            raise ValueError("Суперпользователь должен иметь is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Суперпользователь должен иметь is_superuser=True.")

        # Делегируем непосредственное создание и сохранение методу create_user
        return self.create_user(email, password, **extra_fields)


# Кастомная модель пользователя, наследуемая от стандартного AbstractUser
class User(AbstractUser):
    """Модель сотрудника в системе маршрутизации документов PDM-ERP Gateway."""

    # Вложенный класс-справочник подразделений завода (хранит пары: код в БД + текст для человека)
    class Department(models.TextChoices):
        KB = "KB", "Конструкторское бюро (КБ)"
        OGT = "OGT", "Отдел главного технолога (ОГТ)"
        PDO = "PDO", "Производственно-диспетчерский отдел (ПДО)"
        PEO = "PEO", "Планово-экономический отдел (ПЭО)"
        OMTS = "OMTS", "Отдел снабжения и комплектации (ОМТС)"
        ADMIN = "ADMIN", "Администрация / Нормоконтроль"
        OTD = "OTD", "Отдел технической документации / Архив (ОТД)"

    # Отключаем стандартное обязательное поле username (логин будет по email)
    username = None

    # Уникальный email, который становится основным идентификатором (логином пользователя) при входе
    email = models.EmailField(unique=True, verbose_name="Электронная почта")

    # Необязательные дополнительные поля профиля
    # Подразделение сотрудника (выбор из строго заданного справочника Department)
    department: models.CharField = models.CharField(
        max_length=20,
        choices=Department.choices,
        default=Department.KB,
        verbose_name="Подразделение",
    )

    # Идентификатор чата сотрудника в Telegram для мгновенных уведомлений о статусе документов
    tg_chat_id = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name="Telegram Chat ID",
        help_text="Укажите ID вашего чата в Telegram для получения уведомлений о статусе документов",
    )

    # Указываем Django, что полем для входа (логином) теперь является email
    USERNAME_FIELD = "email"

    # Убираем email из списка дополнительных полей, запрашиваемых при createsuperuser
    REQUIRED_FIELDS = []

    # Привязываем кастомный менеджер к модели User
    objects = CustomUserManager()

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"

    def __str__(self) -> str:
        return str(self.email)
