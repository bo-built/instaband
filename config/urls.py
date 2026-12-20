from django.contrib import admin
from django.urls import path, include
from instaband import api
from instaband import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('usermanager.urls')),
    path('', include('usermanager.api_urls')),
    path(
        '',
        views.Home.as_view(),
        name='home',
    ),
    path(
        'instaband/<str:slug>/',
        views.InstabandDetail.as_view(),
        name='instaband_detail',
    ),
    path(
        'instaband/<str:slug>/shows/<int:show_pk>/manage/',
        views.ShowManager.as_view(),
        name='instaband_show',
    ),
    path(
        'api/instaband/',
        api.InstabandApi.as_view(),
        name='insataband_api'
    ),
    path(
        'api/instaband/<str:slug>/',
        api.InstabandApi.as_view(),
        name='insataband_detail_api'
    ),
    path(
        'api/instaband/<str:slug>/shows/',
        api.ShowApi.as_view(),
        name='show_api'
    ),
    path(
        'api/instaband/<str:slug>/shows/<str:show_pk>/',
        api.ShowApi.as_view(),
        name='show_detail_api'
    ),
    path(
        'api/instaband/<str:slug>/shows/<str:show_pk>/songs/',
        api.SongApi.as_view(),
        name='song_api'
    ),
    path(
        'api/instaband/<str:slug>/shows/<str:show_pk>/songs/<str:song_pk>/',
        api.SongApi.as_view(),
        name='song_detail_api'
    ),
    path(
        'api/instaband/<str:slug>/shows/<str:show_pk>/songs/<str:song_pk>/parts/',
        api.SongPartApi.as_view(),
        name='song_part_api'
    ),
    path(
        'api/instaband/<str:slug>/shows/<str:show_pk>/songs/<str:song_pk>/parts/<int:part_pk>/',
        api.SongPartApi.as_view(),
        name='song_part_detail_api'
    ),
]
