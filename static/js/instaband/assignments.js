document.addEventListener('alpine:init', () => {
    Alpine.data('pageApp', () => ({
        show_api_url: null,
        song_api_url: null,
        show_participants_url: null,
        draft_api_url: null,
        show: {},
        songs: [],
        draft_error_message: null,
        participants: {},
        view: 'songs',
        assignments_loading: false,
        show_loading: true,
        songs_loading: true,
        participants_loading: true,
        selected_role: null,

        async generateAutoDraft() {
            this.assignments_loading = true;
            const csrftoken = getCookie('csrftoken');
            const response = await fetch(this.show.show_draft_api, {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrftoken
                },
                body: JSON.stringify({})
            });
            const data = await response.json();

            if (!response.ok) {
                this.draft_error_message = formatResponseError(data.message);
                return;
            } else {
                this.fetchShow();
                this.fetchSongs();
                this.fetchParticipants();
                this.assignments_loading = false;
            }
        },

        async assignRole(part, participant) {
            if (part.participant == participant) {
                part.participant = null;
            } else {
                part.participant = participant;
                this.selected_role = null;
            }

        },

        async assignDraft(song, part, member) {
            const csrftoken = getCookie('csrftoken');

            if (part.member && part.member.pk == member.pk) {
                payload_member = null;
            } else {
                payload_member = member.pk;
            }

            let payload = {
                'song_pk': song.pk,
                'part_pk': part.pk,
                'assignee_pk': payload_member,
            }

            const response = await fetch(this.show.draft_api_url, {
                method: 'PATCH',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrftoken
                },
                body: JSON.stringify(payload)
            });
            const data = await response.json();

            if (!response.ok) {
                //console.error('Server error:', data.message);

                if (data.message && typeof data.message === 'object') {
                    this.draft_error_message = Object.values(data.message).flat();
                } else if (typeof data.message === 'string') {
                    this.draft_error_message = data.message;
                } else {
                    console.error('Server error:', data);
                    this.draft_error_message = 'So sorry - an unknown error occurred! Try again?';
                }
                return;
            } else {
                Object.assign(part, data)
            }
        },

        getSongRequests(participant, song) {
            if (!song?.parts || !participant) return null;

            for (const part of song.parts) {
                const matchedRequest = part.requests?.find(
                    request => request?.participant?.pk === participant.pk
                );

                if (matchedRequest) {
                    return {
                        part: part,
                        is_top_three: matchedRequest.is_top_three
                    };
                }
            }

            return null;
        },

        async fetchParticipants() {
            this.participants_loading = true;
            const response = await fetch(this.show_participants_url, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                },
            });
            const data = await response.json();
            this.participants = data;
            this.participants_loading = false;
        },

        showRole(participant, song) {
            return song.parts
                .filter(part => part.member?.pk === participant.pk)
                .map(part => part.name);
        },

        async fetchSongs() {
            this.songs_loading = true;
            const response = await fetch(this.song_api_url, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                },
            });
            const data = await response.json();
            this.songs = data;
            this.songs_loading = false;
        },

        async fetchShow() {
            this.show_loading = true;
            const response = await fetch(this.show_api_url, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                },
            });
            const data = await response.json();
            this.show = data;
            this.show_loading = false;
        },

        dataLoading() {
            return this.assignments_loading || this.show_loading || this.participants_loading || this.songs_loading;
        },

        async initPage(show_api_url, song_api_url, show_participants_url) {
            this.show_api_url = show_api_url;
            this.song_api_url = song_api_url;
            this.show_participants_url = show_participants_url;

            this.fetchShow();
            this.fetchSongs();
            this.fetchParticipants();

            //this.draft_api_url = draft_api_url;

        },
    }));
});