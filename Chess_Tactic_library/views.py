from django.urls import reverse_lazy
from django.views.generic import FormView, CreateView, ListView, DetailView
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, render, redirect
from django.contrib.auth.forms import UserCreationForm
from .forms import LoginForm, UpdateProfileForm
from .models import UserProfile, ChessPuzzles
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login
import json
from django.http import JsonResponse
from .models import Game, ChessTactic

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
    
def logout_view(request):
    logout(request)
    return redirect('home') 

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

def users_list(request):
    all_profiles = UserProfile.objects.select_related('user').all()
    current_profile = None
    friends = UserProfile.objects.none()
    other_users = all_profiles

    if request.user.is_authenticated:
        current_profile = all_profiles.filter(user=request.user).first()
        if current_profile:
            friends = current_profile.friends.select_related('user').all()
            exclude_ids = [current_profile.id] + list(friends.values_list('id', flat=True))
            other_users = all_profiles.exclude(id__in=exclude_ids)

    context = {
        'current_profile': current_profile,
        'friends': friends,
        'other_users': other_users,
    }
    return render(request, 'users.html', context)
        
# CAP
# 5455