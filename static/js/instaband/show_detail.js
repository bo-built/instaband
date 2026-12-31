document.addEventListener('alpine:init', () => {
    Alpine.data('pageApp', () => ({
        show: {},
        songs: [],
        signup_is_open: false,
        show_api_url: null,
        participant_api_url: null,
        participant: {},
        song_error_message: null,
        song_success_message: null,
        show_loading: true,
        songs_loading: true,

        countTopThree() {
            count = 0;

            this.songs.forEach(song => {
                song.parts.forEach(part => {
                    if (part.is_top_three) { count++; }
                })
            })
            return count;
        },

        songRequestedPart(song) {
            return song.parts?.find(part => part.is_requested) ?? null;
        },

        async toggleInTopThree(song) {

            const csrftoken = getCookie('csrftoken');
            const part = this.songRequestedPart(song);
            const response = await fetch(part.request_part_api_url, {
                method: 'PATCH',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrftoken
                },
                body: JSON.stringify({})
            });
            const data = await response.json();

            if (!response.ok) {
                // TODO
                return;
            } else {
                part.is_top_three = !part.is_top_three;
            }
        },

        async requestPart(song, requested_part) {
            const cancel_part = requested_part.is_requested;

            const response = await fetch(requested_part.request_part_api_url, {
                method: 'PUT',
                headers: { 'X-CSRFToken': getCookie('csrftoken') }
            });

            if (!response.ok) {
                // TODO: show an error message
                return;
            }

            song.parts.forEach(part => {
                part.is_requested = part === requested_part && !cancel_part;
                if (!part.is_requested) part.is_top_three = false;
            });
        },

        async getSongs() {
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

        async getShow() {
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

        async getParticipant() {
            const response = await fetch(this.participant_api_url, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                },
            });
            const data = await response.json();
            this.participant = data;
        },

        participantInSong(song) {
            return song.parts?.some(
                part => part.participant?.pk == this.participant?.pk
            ) ?? false;
        },

        songIsRequested(song) {
            return song.parts?.some(part => part.is_requested) ?? false;
        },

        songIsTopThree(song) {
            return song.parts?.some(part => part.is_requested && part.is_top_three) ?? false;
        },

        participantSong(song) {
            return {
                participant_is_assigned: this.participantInSong(song),
                song_is_requested: this.songIsRequested(song),
                song_is_top_three: this.songIsTopThree(song)
            }
        },

        partBtnRequestClass(song_status, part) {
            if (part.is_requested) {
                return 'btn-success';
            }
            if (song_status.song_is_requested) {
                return 'btn-subtle';
            }
            return 'btn-outline-dark';
        },

        rowClass(part) {
            if (part.participant && part.participant.pk == this.participant.pk) {
                return 'text-success';
            }
            if (!part.participant) {
                return 'text-danger';
            }

        },

        async initPage(show_api_url, song_api_url, participant_api_url) {
            this.show_api_url = show_api_url;
            this.song_api_url = song_api_url;
            this.participant_api_url = participant_api_url;

            this.getShow();
            this.getSongs();
            this.getParticipant();
        },
    }));
});