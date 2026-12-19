from django.contrib import admin
from django.urls import path, include
from instaband import api

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('usermanager.urls')),
    path('', include('usermanager.api_urls')),
    path(
        'api/instaband/',
        api.InstabandApi.as_view(),
        name='insataband_api'
    ),
    path(
        'api/instaband/<str:slug>/',
        api.InstabandApi.as_view(),
        name='insataband_api'
    ),
]
