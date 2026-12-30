import json

from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DetailView, FormView

from .forms import LoginForm, UpdateProfileForm
from .models import (
    ChessPuzzles,
    ChessTactic,
    Conversation,
    FriendRequest,
    Game,
    Message,
    UserProfile,
)

User = get_user_model()


def update_game(request, game_id):
    if request.method == 'POST':
        data = json.loads(request.body)
        new_fen = data.get('fen')

        game = get_object_or_404(Game, id=1)
        game.fen = new_fen
        game.save()

        return JsonResponse({'status': 'success', 'fen': game.fen})
    return JsonResponse({'status': 'error'}, status=400)


def Main(request):
    return render(request, "main.html")


@login_required(login_url='/login/')
def profile(request):
    message = ""
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)

    if request.method == "POST":
        form = UpdateProfileForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            form.save()

            title_id = request.POST.get("active_title")
            if title_id:
                user_profile.active_title = user_profile.unlocked_titles.filter(pk=title_id).first()
            else:
                user_profile.active_title = None
            user_profile.save(update_fields=["active_title"])

            message = "Profile saved successfully!"
            user_profile.refresh_from_db()
            form = UpdateProfileForm(user=request.user)
    else:
        form = UpdateProfileForm(user=request.user)

    available_titles = list(user_profile.unlocked_titles.all())

    # Без +1, если в шаблоне нет отдельной кнопки "Member"/сброса
    total_items = len(available_titles)
    target_slots = max(3, ((total_items + 2) // 3) * 3)
    empty_title_slots = target_slots - total_items

    return render(request, "profile.html", {
        "form": form,
        "message": message,
        "user_profile": user_profile,
        "available_titles": available_titles,
        "empty_title_slots_range": range(empty_title_slots),
    })

def user_profile_context(request):
    if not request.user.is_authenticated:
        return {'user_profile': None, 'notifications_count': 0}

    profile, _ = UserProfile.objects.get_or_create(user=request.user)

    unread_messages = (
        Message.objects.filter(
            conversation__participants=request.user,
            is_read=False,
        )
        .exclude(sender=request.user)
        # не считаем тех, кого вы заблокировали, и тех, кто заблокировал вас
        .exclude(sender__userprofile__blocked_by=profile)
        .exclude(sender__userprofile__blocked_users=profile)
        .count()
    )
    friend_requests = FriendRequest.objects.filter(to_user=profile).count()

    return {
        'user_profile': profile,
        'notifications_count': unread_messages + friend_requests,
    }


def logout_view(request):
    logout(request)
    return redirect('Main')


class RegisterView(CreateView):
    template_name = 'register.html'
    form_class = UserCreationForm
    success_url = reverse_lazy('Login')


class LoginView(FormView):
    template_name = 'login.html'
    form_class = LoginForm
    success_url = reverse_lazy('Main')

    def form_valid(self, form):
        username = form.cleaned_data['username']
        password = form.cleaned_data['password']
        user = authenticate(self.request, username=username, password=password)
        if user is not None:
            login(self.request, user)
            return super().form_valid(form)
        form.add_error(None, 'Неверный логин или пароль')
        return self.form_invalid(form)


class TacticDetailView(DetailView):
    model = ChessTactic
    template_name = 'tactic_detail.html'
    context_object_name = 'tactic'


class TacticPuzzlesView(DetailView):
    model = ChessPuzzles
    template_name = 'tactic_puzzles.html'
    context_object_name = 'puzzle'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.request.user.is_authenticated:
            user_profile, _ = UserProfile.objects.get_or_create(user=self.request.user)
            context['user_profile'] = user_profile
        else:
            context['user_profile'] = None
        return context


def chess_board_view(request):
    white_tactics = ChessTactic.objects.filter(color='white')
    black_tactics = ChessTactic.objects.filter(color='black')

    if request.user.is_authenticated and hasattr(request.user, 'userprofile'):
        profile = request.user.userprofile
        move_highlight_color = profile.move_highlight_color
        completed_move_color = profile.completed_move_color
    else:
        move_highlight_color = UserProfile._meta.get_field('move_highlight_color').default
        completed_move_color = UserProfile._meta.get_field('completed_move_color').default

    context = {
        'white_tactics': white_tactics,
        'black_tactics': black_tactics,
        'move_highlight_color': move_highlight_color,
        'completed_move_color': completed_move_color
    }
    return render(request, 'openings.html', context)


@login_required
def reset_board_colors(request):
    if request.method == "POST":
        profile = request.user.userprofile
        profile.completed_move_color = '#76cc26'
        profile.move_highlight_color = '#76cc26'
        profile.save()
        return JsonResponse({'status': 'ok'})
    return JsonResponse({'status': 'error'}, status=400)


def _is_blocked_between(sender_user, receiver_user):
    sender_profile, _ = UserProfile.objects.get_or_create(user=sender_user)
    receiver_profile, _ = UserProfile.objects.get_or_create(user=receiver_user)
    blocked_by_receiver = receiver_profile.blocked_users.filter(id=sender_profile.id).exists()
    blocked_by_sender = sender_profile.blocked_users.filter(id=receiver_profile.id).exists()
    return blocked_by_receiver, blocked_by_sender


@login_required(login_url='/login/')
def users_list(request):
    all_profiles = list(UserProfile.objects.select_related('user').all())
    current_profile = None
    friends = UserProfile.objects.none()
    incoming_requests = FriendRequest.objects.none()
    sent_request_user_ids = []
    other_users = all_profiles
    unread_by_user_id = {}
    blocked_ids = set()

    if request.user.is_authenticated:
        current_profile = next((p for p in all_profiles if p.user_id == request.user.id), None)
        if current_profile:
            friends = current_profile.friends.select_related('user').all()
            friend_ids = set(friends.values_list('id', flat=True))

            incoming_requests = FriendRequest.objects.filter(to_user=current_profile).select_related('from_user__user')
            incoming_user_ids = list(incoming_requests.values_list('from_user_id', flat=True))

            sent_request_user_ids = list(
                FriendRequest.objects.filter(from_user=current_profile).values_list('to_user_id', flat=True)
            )

            blocked_ids = set(current_profile.blocked_users.values_list('id', flat=True))

            exclude_ids = {current_profile.id} | friend_ids | set(incoming_user_ids)
            other_users = [p for p in all_profiles if p.id not in exclude_ids]

        unread_qs = (
            Message.objects.filter(
                conversation__participants=request.user,
                is_read=False,
            )
            .exclude(sender=request.user)
            .values('sender_id')
            .annotate(cnt=Count('id'))
        )
        unread_by_user_id = {row['sender_id']: row['cnt'] for row in unread_qs}

    for p in all_profiles:
        p.unread_count = unread_by_user_id.get(p.user_id, 0)
        p.is_blocked = p.id in blocked_ids

    context = {
        'current_profile': current_profile,
        'friends': friends,
        'incoming_requests': incoming_requests,
        'sent_request_user_ids': sent_request_user_ids,
        'other_users': other_users,
        'blocked_profile_ids': list(blocked_ids),
    }
    return render(request, 'users.html', context)


@login_required
@require_POST
def toggle_block_user(request, profile_id):
    current_profile, _ = UserProfile.objects.get_or_create(user=request.user)
    target_profile = get_object_or_404(UserProfile, id=profile_id)

    if current_profile.id != target_profile.id:
        if current_profile.blocked_users.filter(id=target_profile.id).exists():
            current_profile.blocked_users.remove(target_profile)
        else:
            current_profile.blocked_users.add(target_profile)
            current_profile.friends.remove(target_profile)
            FriendRequest.objects.filter(from_user=current_profile, to_user=target_profile).delete()
            FriendRequest.objects.filter(from_user=target_profile, to_user=current_profile).delete()

    return redirect('Users')


@login_required
def unread_counts(request):
    unread_qs = (
        Message.objects.filter(
            conversation__participants=request.user,
            is_read=False,
        )
        .exclude(sender=request.user)
        .values('sender_id')
        .annotate(cnt=Count('id'))
    )
    counts = {str(row['sender_id']): row['cnt'] for row in unread_qs}
    return JsonResponse({'counts': counts})


@login_required
@require_POST
def send_friend_request(request, profile_id):
    current_profile = get_object_or_404(UserProfile, user=request.user)
    target_profile = get_object_or_404(UserProfile, id=profile_id)

    if (
        current_profile.blocked_users.filter(id=target_profile.id).exists()
        or target_profile.blocked_users.filter(id=current_profile.id).exists()
    ):
        return redirect('Users')

    if current_profile != target_profile and target_profile not in current_profile.friends.all():
        reverse_req = FriendRequest.objects.filter(from_user=target_profile, to_user=current_profile).first()
        if reverse_req:
            current_profile.friends.add(target_profile)
            reverse_req.delete()
        else:
            FriendRequest.objects.get_or_create(from_user=current_profile, to_user=target_profile)

    return redirect('Users')


@login_required
@require_POST
def cancel_friend_request(request, profile_id):
    current_profile = get_object_or_404(UserProfile, user=request.user)
    FriendRequest.objects.filter(from_user=current_profile, to_user_id=profile_id).delete()
    return redirect('Users')


@login_required
@require_POST
def accept_friend_request(request, request_id):
    current_profile = get_object_or_404(UserProfile, user=request.user)
    friend_request = get_object_or_404(FriendRequest, id=request_id, to_user=current_profile)

    blocked_by_other, blocked_by_me = _is_blocked_between(request.user, friend_request.from_user.user)
    if blocked_by_other or blocked_by_me:
        friend_request.delete()
        return redirect('Users')

    current_profile.friends.add(friend_request.from_user)
    friend_request.delete()
    return redirect('Users')


@login_required
@require_POST
def decline_friend_request(request, request_id):
    current_profile = get_object_or_404(UserProfile, user=request.user)
    friend_request = get_object_or_404(FriendRequest, id=request_id, to_user=current_profile)
    friend_request.delete()
    return redirect('Users')


@login_required
@require_POST
def remove_friend(request, profile_id):
    current_profile = get_object_or_404(UserProfile, user=request.user)
    target_profile = get_object_or_404(UserProfile, id=profile_id)
    current_profile.friends.remove(target_profile)
    return redirect('Users')


def check_friend_profile(request, profile_id):
    target_profile = get_object_or_404(UserProfile, id=profile_id)

    is_owner = request.user.is_authenticated and target_profile.user == request.user
    is_friend = False
    has_sent_request = False
    blocked_by_target = False

    if request.user.is_authenticated and not is_owner:
        current_profile = get_object_or_404(UserProfile, user=request.user)
        is_friend = current_profile.friends.filter(id=target_profile.id).exists()
        blocked_by_target = target_profile.blocked_users.filter(id=current_profile.id).exists()

    can_view = (not target_profile.closed or is_owner or is_friend) and not blocked_by_target

    return render(request, 'profile.html', {
        'target_profile': target_profile,
        'user_profile': target_profile,
        'is_owner': is_owner,
        'is_friend': is_friend,
        'has_sent_request': has_sent_request,
        'can_view': can_view,
        'blocked_by_target': blocked_by_target,
    })


def get_or_create_dm(user_a, user_b):
    conv = (
        Conversation.objects.annotate(p_count=Count("participants"))
        .filter(p_count=2, participants=user_a)
        .filter(participants=user_b)
        .first()
    )
    if not conv:
        conv = Conversation.objects.create()
        conv.participants.add(user_a, user_b)
    return conv


@login_required
def chat_view(request, user_id):
    other_user = get_object_or_404(User, pk=user_id)
    if other_user.id == request.user.id:
        return redirect('Users')

    blocked_by_other, blocked_by_me = _is_blocked_between(request.user, other_user)
    if blocked_by_other or blocked_by_me:
        return render(
            request,
            "blocked_user.html",
            {
                "other_user": other_user,
                "blocked_by_other": blocked_by_other,
                "blocked_by_me": blocked_by_me,
            },
        )

    conv = get_or_create_dm(request.user, other_user)
    conv.messages.filter(sender=other_user, is_read=False).update(is_read=True)
    messages = conv.messages.select_related("sender")

    return render(
        request,
        "chat.html",
        {
            "conversation": conv,
            "other_user": other_user,
            "messages": messages,
            "blocked_by_other": blocked_by_other,
            "blocked_by_me": blocked_by_me,
        },
    )


@login_required
@require_POST
def send_message(request, user_id):
    other_user = get_object_or_404(User, pk=user_id)
    if other_user.id == request.user.id:
        return JsonResponse({"error": "Cannot message yourself."}, status=400)

    blocked_by_other, blocked_by_me = _is_blocked_between(request.user, other_user)
    if blocked_by_other:
        return JsonResponse(
            {"error": "Пользователь ограничил отправку сообщений."},
            status=403,
        )
    if blocked_by_me:
        return JsonResponse(
            {"error": "Вы заблокировали этого пользователя. Разблокируйте его, чтобы писать."},
            status=403,
        )

    conv = get_or_create_dm(request.user, other_user)

    try:
        data = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    text = (data.get("text") or "").strip()
    if not text:
        return JsonResponse({"error": "Empty message"}, status=400)

    msg = Message.objects.create(
        conversation=conv,
        sender=request.user,
        text=text,
    )
    conv.save(update_fields=["updated_at"])

    return JsonResponse(
        {
            "id": msg.id,
            "sender_id": msg.sender_id,
            "text": msg.text,
            "created_at": msg.created_at.strftime("%H:%M"),
        },
        status=201,
    )


@login_required
def poll_messages(request, user_id):
    other_user = get_object_or_404(User, pk=user_id)
    conv = get_or_create_dm(request.user, other_user)
    blocked_by_other, blocked_by_me = _is_blocked_between(request.user, other_user)

    try:
        after_id = max(0, int(request.GET.get("after_id", 0)))
    except (TypeError, ValueError):
        after_id = 0

    qs = conv.messages.filter(id__gt=after_id).select_related("sender")
    qs.filter(sender=other_user, is_read=False).update(is_read=True)

    items = [
        {
            "id": m.id,
            "sender_id": m.sender_id,
            "text": m.text,
            "created_at": m.created_at.strftime("%H:%M"),
        }
        for m in qs
    ]
    return JsonResponse({
        "messages": items,
        "blocked_by_other": blocked_by_other,
        "blocked_by_me": blocked_by_me,
    })