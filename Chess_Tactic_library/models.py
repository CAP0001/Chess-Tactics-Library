from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django import forms
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.conf import settings

class Title(models.Model):
    name = models.CharField(max_length=50, unique=True)
    css_class = models.CharField(max_length=50, default='status-member')

    def __str__(self):
        return self.name


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    description = models.TextField(max_length=500, blank=True, default='')
    move_highlight_color = models.CharField(max_length=7, default='#76cc26')
    completed_move_color = models.CharField(max_length=7, default='#76cc26')
    friends = models.ManyToManyField('self', blank=True)
    closed = models.BooleanField(default=False)
    background = models.ImageField(upload_to='backgrounds/', blank=True, null=True)
    lichess_account = models.URLField(max_length=500, blank=True, null=True)
    chesscom_account = models.URLField(max_length=500, blank=True, null=True)
    blocked_users = models.ManyToManyField('self', symmetrical=False, blank=True, related_name='blocked_by')

    unlocked_titles = models.ManyToManyField(Title, blank=True, related_name='users_with_title')
    active_title = models.ForeignKey(
        Title,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='active_profiles',
    )

    def get_status(self):
        if self.active_title:
            return {
                'name': self.active_title.name,
                'class': self.active_title.css_class,
            }
        return None

    def __str__(self):
        return self.user.username

class FriendRequest(models.Model):
    from_user = models.ForeignKey(UserProfile, related_name='sent_requests', on_delete=models.CASCADE)
    to_user = models.ForeignKey(UserProfile, related_name='received_requests', on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('from_user', 'to_user')

    def __str__(self):
        return f"{self.from_user} -> {self.to_user}"

class Game(models.Model):
  fen = models.CharField(
      max_length=100,
      default='rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1',
  )
  updated_at = models.DateTimeField(auto_now=True)

  def __str__(self):
    return f'Game {self.id} - {self.updated_at}'

class ChessTactic(models.Model):
    COLOR_CHOICES = [
        ('white', 'За белых'),
        ('black', 'За черных'),
    ]

    title = models.CharField(max_length=200, verbose_name='Название дебюта')
    color = models.CharField(
        max_length=10, choices=COLOR_CHOICES, default='white', verbose_name='Цвет'
    )
    fen = models.CharField(
        max_length=100,
        default='rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1',
    )
    moves_sequence = models.JSONField(verbose_name='Последовательность ходов', default=list)
    description = models.TextField(blank=True, verbose_name='Описание')

    def __str__(self):
        return f'{self.title} ({self.get_color_display()})'

class ChessPuzzles(models.Model):
    COLOR_CHOICES = [
        ('white', 'За белых'),
        ('black', 'За черных'),
    ]
    tactic = models.ForeignKey(
    ChessTactic, 
    on_delete=models.SET_NULL, 
    null=True, 
    blank=True, 
    related_name='puzzles', 
    verbose_name='Дебют'
)
    TASK_TYPE_CHOICES = [
        ('opening', 'Дебют / Теория'),
        ('tactic', 'Тактическая задача / Закрепление'),
    ]

    title = models.CharField(max_length=200, verbose_name='Название задачи')
    color = models.CharField(
        max_length=10, choices=COLOR_CHOICES, default='white', verbose_name='Цвет'
    )
    task_type = models.CharField(
        max_length=20, choices=TASK_TYPE_CHOICES, default='tactic', verbose_name='Тип задания'
    )
    fen = models.CharField(
        max_length=100,
        default='rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1',
        verbose_name='Начальный FEN позиции'
    )
    moves_sequence = models.JSONField(
        verbose_name='Правильная последовательность ходов (решение)', 
        default=list
    )
    hint = models.CharField(
        max_length=255, 
        blank=True, 
        verbose_name='Подсказка для игрока'
    )

    def __str__(self):
        return f'{self.title} ({self.get_task_type_display()})'

@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    UserProfile.objects.get_or_create(user=instance)

class Conversation(models.Model):
    participants = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="conversations",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]


class Message(models.Model):
    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name="messages",
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sent_messages",
    )
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ["created_at"]

#---------------------------SIGNALS-----------------------------------#

from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import UserProfile, Title

@receiver(post_save, sender=UserProfile)
def assign_default_member_title(sender, instance, created, **kwargs):
    if created:
        member_title = Title.objects.filter(name__iexact="Member").first()
        if member_title:
            instance.unlocked_titles.add(member_title)
            if not instance.active_title:
                instance.active_title = member_title
                instance.save(update_fields=["active_title"])
