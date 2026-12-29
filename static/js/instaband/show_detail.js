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

        countTopThree() {
            count = 0;

            this.songs.forEach(song => {
                song.parts.forEach(part => {
                    if (part.is_top_three) { count++; }
                })
            })
            return count;
        },

        async toggleInTopThree(part) {

            const csrftoken = getCookie('csrftoken');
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
            if (requested_part.is_requested) {
                cancel_part = true;
            } else {
                cancel_part = false;
            }
            const csrftoken = getCookie('csrftoken');
            const response = await fetch(requested_part.request_part_api_url, {
                method: 'PUT',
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
                if (cancel_part) {
                    requested_part.is_requested = false;
                    requested_part.is_top_three = false;
                } else {
                    song.parts.forEach(part => {
                        if (part == requested_part) {
                            part.is_requested = true;
                        } else {
                            part.is_requested = false;
                            part.is_top_three = false;
                        }
                    });
                }
            }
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
            this.songs.forEach(song => {
                // song.new_part = { name: null };
            });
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