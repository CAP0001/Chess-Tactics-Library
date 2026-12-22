from Chess_Tactic_library import views
from django.urls import path

urlpatterns = [
    path('', views.Main, name='Main'),
    path('profile/', views.profile, name='Profile'),
    path('register/', views.RegisterView.as_view(), name='Register'),
    path('login/', views.LoginView.as_view(), name='Login'),
    path('logout/', views.logout_view, name='logout'), 
    path('game/', views.chess_board_view, name='chess_board'),
    path('update/<int:game_id>/', views.update_game, name='update_game'),
    path('tactic/<int:pk>/', views.TacticDetailView.as_view(), name='tactic_detail'),
    path('chess_puzzles/<int:pk>/', views.TacticPuzzlesView.as_view(), name='tactic_puzzles'),
    path('users', views.users_list, name='Users'),
    path('users/send-request/<int:profile_id>/', views.send_friend_request, name='send_friend_request'),
    path('users/cancel-request/<int:profile_id>/', views.cancel_friend_request, name='cancel_friend_request'),
    path('users/accept-request/<int:request_id>/', views.accept_friend_request, name='accept_friend_request'),
    path('users/decline-request/<int:request_id>/', views.decline_friend_request, name='decline_friend_request'),
    path('users/remove-friend/<int:profile_id>/', views.remove_friend, name='remove_friend'),
    path('users/check-friend-profile/<int:profile_id>/', views.check_friend_profile, name='check_friend_profile'),
    path("chat/<int:user_id>/", views.chat_view, name="chat_with_user"),
    path("chat/<int:user_id>/send/", views.send_message, name="chat_send"),
    path("chat/<int:user_id>/poll/", views.poll_messages, name="chat_poll"),
    path('chat/unread-counts/', views.unread_counts, name='chat_unread_counts'),
    path('users/toggle-block/<int:profile_id>/', views.toggle_block_user, name='toggle_block_user'),

]