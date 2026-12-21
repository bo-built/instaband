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
        'invitation/<uuid:token>/',
        views.AcceptInvitation.as_view(),
        name='accept_invitation',
    ),
    path(
        'instaband/<str:slug>/',
        views.InstabandDetail.as_view(),
        name='instaband_detail',
    ),
    path(
        'instaband/<str:slug>/admin/',
        views.InstabandAdmin.as_view(),
        name='instaband_admin',
    ),
    path(
        'instaband/<str:slug>/shows/<int:show_pk>/',
        views.Show.as_view(),
        name='instaband_show',
    ),
    path(
        'instaband/<str:slug>/shows/<int:show_pk>/manage/',
        views.ShowAdminView.as_view(),
        name='instaband_show_admin',
    ),
    path(
        'api/invitations/',
        api.InstabandInvitationApi.as_view(http_method_names=['get', 'options']),
        name='insataband_get_invitations_api'
    ),
    path(
        'api/invitations/<uuid:token>/accept/',
        api.InstabandAcceptInvitationApi.as_view(http_method_names=['post', 'options']),
        name='insataband_accept_invitation_api'
    ),
    path(
        'api/invitations/<uuid:token>/decline/',
        api.InstabandDeclineInvitationApi.as_view(http_method_names=['post', 'options']),
        name='insataband_decline_invitation_api'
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
        'api/instaband/<str:slug>/invitations/',
        api.InstabandInvitationApi.as_view(http_method_names=['post', 'options']),
        name='insataband_invitation_api'
    ),
    path(
        'api/instaband/<str:slug>/invitations/<str:token>/delete/',
        api.InstabandInvitationApi.as_view(http_method_names=['delete', 'options']),
        name='insataband_invitation_delete_api'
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
    path(
        'api/instaband/<str:slug>/shows/<str:show_pk>/requestpart/',
        api.SongRoleRequestApi.as_view(),
        name='insataband_request_part_api'
    ),
]
