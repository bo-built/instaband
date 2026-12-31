document.addEventListener('alpine:init', () => {
    Alpine.data('pageApp', () => ({
        show: [],
        songs: [],
        new_song: {},
        show_api_url: null,
        song_api_url: null,
        instaband_api_url: null,
        instaband: {},
        song_error_message: null,
        show_error_message: null,
        show_success_message: null,
        new_show: {}, //  TODO this just avoids a form conflict
        edit_details: false,
        deleteShowModal: null,
        deleteSongModal: null,
        deleteSongTarget: {},
        suggestions_loading: false,
        suggestions_theme: null,
        suggestions_error: null,
        suggested_songs: [],
        submitting_song: false,
        data_loaded: false,

        async fetchSuggestions(clear_current_suggestions) {
            this.suggestions_loading = true;
            this.suggestions_error = null;
            if (clear_current_suggestions) {
                this.suggested_songs = [];
            }
            let excludes = this.songs.map(({ title, artist }) => ({ title, artist }));
            let formatted_suggestions = this.suggested_songs.map(({ title, artist }) => ({ title, artist }));
            excludes = [...formatted_suggestions, ...excludes]
            const csrftoken = getCookie('csrftoken');
            const payload = {
                theme: this.suggestions_theme,
                exclude: excludes,
            }
            const response = await fetch('/api/setlists/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrftoken
                },
                body: JSON.stringify(payload)
            });
            const data = await response.json();

            if (!response.ok) {
                this.suggestions_error = data.error;
                this.suggestions_loading = false;
            } else {
                this.suggested_songs = [...this.suggested_songs, ...data.songs];
                this.suggestions_loading = false;
            }
        },

        async addSongFronSuggestion(suggestion) {
            this.suggestions_error = null;
            suggestion.loading = true;
            const csrftoken = getCookie('csrftoken');
            const response = await fetch(this.song_api_url, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrftoken
                },
                body: JSON.stringify(suggestion)
            });
            const data = await response.json();

            if (!response.ok) {
                this.suggestions_error = formatResponseError(data.message);
                return;
            } else {
                data.new_part = { name: null };
                this.songs.push(data);
                this.suggested_songs = this.suggested_songs.filter(s => s !== suggestion);
            }
        },

        toggleEditPartName(part) {
            part.draft_name = clone(part.name);
            part.is_editing = true;
        },

        undoEditPartName(part) {
            part.name = part.draft_name;
            part.draft_name = {};
            part.is_editing = false;
        },

        async updatePartName(part) {

            const csrftoken = getCookie('csrftoken');
            const payload = {
                name: part.name,
            }
            const response = await fetch(part.api_url, {
                method: 'PATCH',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrftoken
                },
                body: JSON.stringify(payload)
            });
            const data = await response.json();

            if (!response.ok) {
                return;
            } else {
                Object.assign(part, data);
                part.is_editing = false;
                part.draft_name = {};
            }
        },

        toggleEditSong(song) {
            song.draft = clone(song);
            song.is_editing = true;
        },

        undoEditSong(song) {
            song.title = song.draft.title;
            song.artist = song.draft.artist;
            song.reference_link = song.draft.reference_link;
            song.draft = {};
            song.is_editing = false;
        },

        async updateSong(song) {
            const csrftoken = getCookie('csrftoken');
            const payload = {
                title: song.title,
                artist: song.artist,
                reference_link: song.reference_link,
            }
            const response = await fetch(song.api_url, {
                method: 'PATCH',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrftoken
                },
                body: JSON.stringify(payload)
            });
            const data = await response.json();

            if (!response.ok) {
                return;
            } else {
                Object.assign(song, data);
                song.is_editing = false;
            }
        },

        advanceShow() {
            this.changeShowState(this.show.advance_api_url);
        },

        reverseShow() {
            this.changeShowState(this.show.reverse_api_url);
        },

        async changeShowState(direction_url) {
            const csrftoken = getCookie('csrftoken');
            const response = await fetch(direction_url, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrftoken
                },
                body: JSON.stringify({})
            });
            const data = await response.json();

            if (!response.ok) {
                return;
            } else {
                Object.assign(this.show, data);
            }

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
            this.submitting_song = true;
            const csrftoken = getCookie('csrftoken');
            const response = await fetch(this.song_api_url, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrftoken
                },
                body: JSON.stringify(this.new_song)
            });
            const data = await response.json();

            if (!response.ok) {
                this.song_error_message = formatResponseError(data.message);
                this.submitting_song = false;
                return;
            } else {
                data.new_part = { name: null };
                this.songs.push(data);
                this.new_song = {};
                this.submitting_song = false;
            }
        },

        openDeleteSongModal(song) {
            this.deleteSongTarget = song;
            this.deleteSongModal.show();
        },

        closeDeleteSongModal() {
            this.deleteSongModal.hide();
            this.deleteSongTarget = {};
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
                    this.songs = this.songs.filter(i => i.pk !== song.pk);
                    this.closeDeleteSongModal();
                }
            } catch (error) {
                console.error('Failed to delete song:', error);
            }

        },

        async addPartToSong(song) {
            const csrftoken = getCookie('csrftoken');
            const response = await fetch(song.parts_api_url, {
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
                this.song.new_part = {};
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

        openDeleteShowModal() {
            this.deleteShowModal.show();
        },

        closeDeleteShowModal() {
            this.deleteShowModal.hide();
        },

        async deleteShow() {
            try {
                let payload = {};
                const response = await fetch(this.show.api_url, {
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
                    window.location.href = this.instaband.homepage_url;
                }
            } catch (error) {
                console.error('Failed to delete show:', error);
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
                song.new_part = { name: null };
            });
        },

        async getInstaband() {
            const response = await fetch(this.instaband_api_url, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                },
            });
            const data = await response.json();
            this.instaband = data;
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
            this.suggestions_theme = this.show.name;
        },

        async initPage(instaband_api_url, show_api_url, song_api_url) {
            this.show_api_url = show_api_url;
            this.song_api_url = song_api_url;
            this.instaband_api_url = instaband_api_url;

            await Promise.all([
                this.getInstaband(),
                this.getShow(),
                this.getSongs(),
            ]);
            this.data_loaded = true;

            this.deleteShowModal = new bootstrap.Modal(this.$refs.deleteShowModal);
            this.$refs.deleteShowModal.addEventListener('hide.bs.modal', () => {
                if (document.activeElement instanceof HTMLElement) {
                    document.activeElement.blur();
                }
            });

            this.deleteSongModal = new bootstrap.Modal(this.$refs.deleteSongModal);
            this.$refs.deleteSongModal.addEventListener('hide.bs.modal', () => {
                if (document.activeElement instanceof HTMLElement) {
                    document.activeElement.blur();
                }
            });
        },
    }));
});