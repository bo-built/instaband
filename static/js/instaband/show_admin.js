document.addEventListener('alpine:init', () => {
    Alpine.data('pageApp', () => ({
        show: [],
        new_song: {},
        show_api_url: null,
        song_error_message: null,
        show_error_message: null,
        new_show: {}, //  TODO this just avoids a form conflict
        edit_details: false,

        async toggleShowPublishStatus(){
            const csrftoken = getCookie('csrftoken');
            await fetch(this.show.api_url, {
                method: 'PATCH',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrftoken
                },
                body: JSON.stringify({'published': !this.show.published})
            });

            this.show.published = !this.show.published;
        },

        async updateShowMetaData() {
            this.show_error_message = null;
            const csrftoken = getCookie('csrftoken');
            const response = await fetch(this.show.api_url, {
                method: 'PATCH',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrftoken
                },
                body: JSON.stringify(this.show)
            });
            const data = await response.json();

            if (!response.ok) {
                this.show_error_message = 'So sorry - an unknown error occurred! Try again?';
            } else {
                this.edit_details = false;
                this.show_error_message = null;
            }
        },

        async createSong() {
            this.song_error_message = null;
            const csrftoken = getCookie('csrftoken');
            const response = await fetch(this.show.songs_api_url, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrftoken
                },
                body: JSON.stringify(this.new_song)
            });
            const data = await response.json();

            if (!response.ok) {
                //console.error('Server error:', data.message);

                if (data.message && typeof data.message === 'object') {
                    this.song_error_message = Object.values(data.message).flat();
                } else if (typeof data.message === 'string') {
                    this.song_error_message = data.message;
                } else {
                    console.error('Server error:', data);
                    this.song_error_message = 'So sorry - an unknown error occurred! Try again?';
                }
                return;
            } else {
                this.show.songs.push(data);
                this.new_song = {};
            }
        },

        async deleteSong(song) {
            try {
                let payload = {};
                const response = await fetch(song.api_url, {
                    method: 'DELETE',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': getCookie('csrftoken'),
                    },
                    body: JSON.stringify(payload),
                });

                const data = await response.json();

                if (!response.ok) {
                    console.error('Validation errors:', data);
                    return;
                } else {
                    this.show.songs = this.show.songs.filter(i => i.pk !== song.pk);
                }
            } catch (error) {
                console.error('Failed to delete song:', error);
            }

        },

        async addPartToSong(song) {
            const csrftoken = getCookie('csrftoken');
            const response = await fetch(song.song_parts_api_url, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrftoken
                },
                body: JSON.stringify(this.song.new_part)
            });
            const data = await response.json();

            if (!response.ok) {
                //console.error('Server error:', data.message);

                if (data.message && typeof data.message === 'object') {
                    this.song_error_message = Object.values(data.message).flat();
                } else if (typeof data.message === 'string') {
                    this.song_error_message = data.message;
                } else {
                    console.error('Server error:', data);
                    this.song_error_message = 'So sorry - an unknown error occurred! Try again?';
                }
                return;
            } else {
                song.parts.push(data);
                song.new_part = {};
            }
        },

        async deletePart(song, part) {
            try {
                let payload = {};
                const response = await fetch(part.api_url, {
                    method: 'DELETE',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': getCookie('csrftoken'),
                    },
                    body: JSON.stringify(payload),
                });

                const data = await response.json();

                if (!response.ok) {
                    console.error('Validation errors:', data);
                    return;
                } else {
                    song.parts = song.parts.filter(i => i.pk !== part.pk);
                }
            } catch (error) {
                console.error('Failed to delete part:', error);
            }

        },

        toLocalDateTime(value) {
            if (!value) return '';

            const date = new Date(value);
            const offset = date.getTimezoneOffset() * 60000;

            return new Date(date.getTime() - offset)
                .toISOString()
                .slice(0, 16);
        },

        async initPage(show_api_url) {
            this.show_api_url = show_api_url;
            const response = await fetch(this.show_api_url, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                },
            });
            const data = await response.json();
            this.show = data;
            this.show.show_time = this.toLocalDateTime(data.show_time);
            this.show.signup_deadline = this.toLocalDateTime(data.signup_deadline);

        },
    }));
});