from django.contrib import admin
from django.urls import path, include
from django.views.generic import TemplateView
from notes_app.openapi import openapi_schema
from notes_app.about import about_view
from django.views.decorators.csrf import csrf_exempt

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('users.urls')),
    path('', include('notes.urls')),
    path('openapi.json', openapi_schema, name='openapi-schema'),
    path('about', about_view, name='about'),
    path('app/', csrf_exempt(TemplateView.as_view(template_name='index.html')), name='frontend'),
]