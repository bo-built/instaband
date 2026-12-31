from django.contrib import admin
from django.urls import path, include
from instaband.apis import (
    instaband_api,
    show_api,
    song_api,
    participant_api,
    setlist_suggester_api,
)

from instaband import views
from usermanager.views import About

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('usermanager.urls')),
    path('', include('usermanager.api_urls')),
    path(
        'about/',
        About.as_view(),
        name='about',
    ),
    path(
        'help/',
        views.Help.as_view(),
        name='help',
    ),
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
        'instaband/<str:slug>/shows/<int:show_pk>/manage/assignments/',
        views.ShowAdminAssignmentsView.as_view(),
        name='instaband_show_assingments_admin',
    ),
    path(
        'api/invitations/',
        participant_api.MembershipInvitationApi.as_view(http_method_names=['get', 'options']),
        name='instaband_get_invitations_api'
    ),
    path(
        'api/invitations/<int:pk>/accept/',
        participant_api.MembershipInvitationApi.as_view(http_method_names=['post', 'options']),
        name='instaband_accept_invitation_api'
    ),
    path(
        'api/invitations/<int:pk>/decline/',
        participant_api.MembershipInvitationApi.as_view(http_method_names=['delete', 'options']),
        name='instaband_decline_invitation_api'
    ),
    path(
        'api/setlists/',
        setlist_suggester_api.SetlistSuggesterApi.as_view(http_method_names=['post', 'options']),
        name='setlist_suggester_api'
    ),
    path(
        'api/setlists/songparts/',
        setlist_suggester_api.InstrumentSuggesterApi.as_view(http_method_names=['post', 'options']),
        name='parts_suggester_api'
    ),
    path(
        'api/instaband/',
        instaband_api.InstabandApi.as_view(http_method_names=['get', 'post', 'options']),
        name='instaband_api'
    ),
    path(
        'api/instaband/<str:slug>/',
        instaband_api.InstabandApi.as_view(http_method_names=['get', 'patch', 'delete', 'options']),
        name='instaband_detail_api'
    ),
    path(
        'api/instaband/<str:slug>/participants/',
        participant_api.ParticipantApi.as_view(http_method_names=['get', 'options']),
        name='instaband_participants_api'
    ),
    path(
        'api/instaband/<str:slug>/participants/<int:participant_pk>/',
        participant_api.ParticipantApi.as_view(
            http_method_names=['delete', 'get', 'patch', 'options']),
        name='instaband_participant_api'
    ),
    path(
        'api/instaband/<str:slug>/invitations/',
        participant_api.ParticipantInvitationApi.as_view(
            http_method_names=['get', 'post', 'options']
        ),
        name='instaband_invitations_api'
    ),
    path(
        'api/instaband/<str:slug>/invitations/<int:pk>/',
        participant_api.ParticipantInvitationApi.as_view(
            http_method_names=['get', 'delete', 'options']
        ),
        name='instaband_invitation_api'
    ),
    path(
        'api/instaband/<str:slug>/shows/',
        show_api.ShowApi.as_view(http_method_names=['get', 'post', 'options']),
        name='show_api'
    ),
    path(
        'api/instaband/<str:slug>/shows/upcoming/',
        show_api.UpcomingShowsApi.as_view(http_method_names=['get', 'options']),
        name='upcoming_shows_api'
    ),
    path(
        'api/instaband/<str:slug>/shows/<str:show_pk>/',
        show_api.ShowApi.as_view(http_method_names=['get', 'patch', 'delete', 'options']),
        name='show_detail_api'
    ),
    path(
        'api/instaband/<str:slug>/shows/<str:show_pk>/state/<str:direction>/',
        show_api.ShowStateApi.as_view(http_method_names=['post', 'options']),
        name='show_state_api'
    ),
    path(
        'api/instaband/<str:slug>/shows/<str:show_pk>/participants/',
        show_api.ShowParticipantApi.as_view(),
        name='show_participant_api'
    ),
    path(
        'api/instaband/<str:slug>/shows/<str:show_pk>/draft/',
        show_api.SongDraftApi.as_view(http_method_names=['put', 'delete', 'options']),
        name='show_draft_api'
    ),
    path(
        'api/instaband/<str:slug>/shows/<str:show_pk>/draft/lock/',
        show_api.ShowLockApi.as_view(http_method_names=['patch', 'options']),
        name='show_lock_api'
    ),
    path(
        'api/instaband/<str:slug>/shows/<str:show_pk>/draft/<int:part_pk>/lock/',
        song_api.RoleLockApi.as_view(http_method_names=['patch']),
        name='lock_part_api'
    ),
    path(
        'api/instaband/<str:slug>/shows/<str:show_pk>/draft/<int:part_pk>/',
        show_api.SongDraftApi.as_view(http_method_names=['patch', 'options']),
        name='assign_part_api'
    ),
    path(
        'api/instaband/<str:slug>/shows/<str:show_pk>/songs/',
        song_api.SongApi.as_view(),
        name='song_api'
    ),
    path(
        'api/instaband/<str:slug>/shows/<str:show_pk>/songs/<str:song_pk>/',
        song_api.SongApi.as_view(),
        name='song_detail_api'
    ),
    path(
        'api/instaband/<str:slug>/shows/<str:show_pk>/songs/<str:song_pk>/parts/',
        song_api.SongPartApi.as_view(http_method_names=['get', 'post', 'options']),
        name='song_parts_api'
    ),
    path(
        'api/instaband/<str:slug>/shows/<str:show_pk>/songs/<str:song_pk>/parts/<int:part_pk>/',
        song_api.SongPartApi.as_view(http_method_names=['get', 'delete', 'patch', 'options']),
        name='song_part_api'
    ),
    path(
        'api/instaband/<str:slug>/shows/<str:show_pk>/songs/<str:song_pk>/requestpart/<int:part_pk>/',  # noqa
        song_api.RoleRequestApi.as_view(),
        name='instaband_request_part_api'
    ),
]
