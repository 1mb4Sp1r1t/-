from django.urls import path

from . import views

urlpatterns = [
    path('', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('formulas/', views.formula_list, name='formulas'),
    path('formulas/<int:pk>/delete/', views.formula_delete, name='formula_delete'),
    path('results/', views.results, name='results'),
    path('users/', views.user_list, name='users'),
    path('users/create/', views.user_create, name='user_create'),
]