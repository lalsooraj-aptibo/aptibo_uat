from django.urls import path
from . import views
from .views import *

urlpatterns = [
    path('pricings', site_pricing, name='site_pricing'),
    path('aptibot', aptibot_prd, name='aptibot_prd'),
    path('contact', site_contact, name='site_contact'),
    path('',site_home,name='site_home'),
    path('terms_and_condition_refund/', terms_and_condition_refund, name='terms_and_condition_refund'),
    path('privacy_policy/', privacy_policy, name='privacy_policy'),
    path('cookie_policy/', cookie_policy, name='cookie_policy'),


]