document.addEventListener('alpine:init', () => {
    Alpine.data('pageApp', () => ({
        show_api_url: null,
        draft_api_url: null,
        show: { songs: [] },
        draft_error_message: null,
        participants: {},
        view: 'songs',
        songs_loaded: false,
        participants_loaded: false,

        async generateAutoDraft() {
            const csrftoken = getCookie('csrftoken');
            const response = await fetch(this.show.draft_api_url, {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrftoken
                },
                body: JSON.stringify({})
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
                this.show = data;
                if (this.view == 'participants') {
                    this.fetchParticipants();
                }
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

        async fetchParticipants() {
            this.participants_loaded = false;
            const response = await fetch(this.draft_api_url, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                },
            });
            const data = await response.json();
            this.participants = data;
            this.view = 'participants';
            this.participants_loaded = true;
        },

        async fetchSongs() {
            this.songs_loaded = false;
            const response = await fetch(this.show_api_url, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                },
            });
            const data = await response.json();
            this.show = data;
            this.songs_loaded = true;
            this.view = 'songs';
        },

        showRole(participant, song) {
            return song.parts
                .filter(part => part.member?.pk === participant.pk)
                .map(part => part.name);
        },

        async initPage(show_api_url, draft_api_url) {
            this.show_api_url = show_api_url;
            this.draft_api_url = draft_api_url;
            this.fetchSongs();
            this.fetchParticipants();

        },
    }));
});