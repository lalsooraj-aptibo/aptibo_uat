
from django.shortcuts import render

from django.http import  HttpResponse
def site_pricing(request):
    context = {'response_content': ''}

    return render(request, 'site_pricing.html',context)

def site_contact(request):
    return render(request,'site_contact.html')

def site_home(request):
    return render(request,'site_home.html')
def terms_and_condition_refund(request):
    return render(request,'terms_and_condition_refund.html')

def privacy_policy(request):
    return render(request,'privacy_policy.html')

def cookie_policy(request):
    return render(request,'cookie_policy.html')

def aptibot_prd(request):
    return render(request,'aptibot_product.html')