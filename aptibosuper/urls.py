# project/urls.py
from django.contrib import admin
from django.urls import path
from . import views
from .views import *


urlpatterns = [

    path('superuser/login/', views.superuser_login_aptibo, name='superuser_login_aptibo'),
    path('superuser/dashboard/', views.superuser_dashboard_aptibo, name='superuser_dashboard_aptibo'),
    path('superuser/password-reset/', views.superuser_password_reset_aptibo, name='superuser_password_reset_aptibo'),
    path('superuser/logout/', views.superuser_logout_aptibo, name='superuser_logout_aptibo'),
    path('superuser/business/<int:business_id>/', views.superuser_business_detail_aptibo, name='superuser_business_detail_aptibo'),



    path('superuser/upload-aptiboship-files/', views.upload_aptiboship_files, name='upload_aptiboship_files'),
    path('superuser/edit-aptiboship-file/<int:file_id>/', views.edit_aptiboship_file, name='edit_aptiboship_file'),
    path('superuser/delete-aptiboship-file/<int:file_id>/', views.delete_aptiboship_file,
         name='delete_aptiboship_file'),




]