from django.urls import reverse_lazy
from django.views.generic import FormView, CreateView, ListView, DetailView
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, render, redirect
from django.contrib.auth.forms import UserCreationForm
from .forms import LoginForm, UpdateProfileForm
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
import json
from django.http import JsonResponse
from .models import Game, ChessTactic, FriendRequest, UserProfile, ChessPuzzles
from django.views.decorators.http import require_POST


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
            message = "Profile saved successfully!"
            user_profile.refresh_from_db()
            form = UpdateProfileForm(user=request.user)
    else:
        form = UpdateProfileForm(user=request.user)

    return render(request, "profile.html", {
        "form": form,
        "message": message,
        "user_profile": user_profile
    })

def user_profile_context(request):
    if request.user.is_authenticated:
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        return {'user_profile': profile}
    return {'user_profile': None}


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
        else:
            form.add_error(None, 'Невірний логін або пароль')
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
    return render(request, 'board.html', context)


@login_required
def reset_board_colors(request):
    if request.method == "POST":
        profile = request.user.userprofile
        profile.completed_move_color = '#76cc26'
        profile.move_highlight_color = '#76cc26'
        profile.save()
        return JsonResponse({'status': 'ok'})
    return JsonResponse({'status': 'error'}, status=400)

@login_required(login_url='/login/')
def users_list(request):
    all_profiles = UserProfile.objects.select_related('user').all()
    current_profile = None
    friends = UserProfile.objects.none()
    incoming_requests = FriendRequest.objects.none()
    sent_request_user_ids = []
    other_users = all_profiles

    if request.user.is_authenticated:
        current_profile = all_profiles.filter(user=request.user).first()
        if current_profile:
            friends = current_profile.friends.select_related('user').all()

            # Входящие заявки в друзья
            incoming_requests = FriendRequest.objects.filter(to_user=current_profile).select_related('from_user__user')
            incoming_user_ids = list(incoming_requests.values_list('from_user_id', flat=True))

            # Исходящие заявки (кому мы уже кинули запрос)
            sent_request_user_ids = list(
                FriendRequest.objects.filter(from_user=current_profile).values_list('to_user_id', flat=True)
            )

            # Исключаем себя, друзей и тех, кто уже кинул нам заявку
            exclude_ids = [current_profile.id] + list(friends.values_list('id', flat=True)) + incoming_user_ids
            other_users = all_profiles.exclude(id__in=exclude_ids)

    context = {
        'current_profile': current_profile,
        'friends': friends,
        'incoming_requests': incoming_requests,
        'sent_request_user_ids': sent_request_user_ids,
        'other_users': other_users,
    }
    return render(request, 'users.html', context)


@login_required
@require_POST
def send_friend_request(request, profile_id):
    current_profile = get_object_or_404(UserProfile, user=request.user)
    target_profile = get_object_or_404(UserProfile, id=profile_id)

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

    if request.user.is_authenticated and not is_owner:
        current_profile = get_object_or_404(UserProfile, user=request.user)
        is_friend = current_profile.friends.filter(id=target_profile.id).exists()

    can_view = not target_profile.closed or is_owner or is_friend

    return render(request, 'profile.html', {
        'target_profile': target_profile,
        'user_profile': target_profile,
        'is_owner': is_owner,
        'is_friend': is_friend,
        'has_sent_request': has_sent_request,
        'can_view': can_view,
    })

# CAP
# 5455