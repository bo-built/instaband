document.addEventListener('alpine:init', () => {
    Alpine.data('pageApp', () => ({
        show: {},
        requested_parts: [],
        show_api_url: null,
        song_error_message: null,
        song_success_message: null,

        countTopThree() {
            return (this.requested_parts || []).filter(item => item.is_top_three).length;
        },

        partIsRequested(part) {
            return (this.requested_parts || []).some(item => item.part.pk === part.pk);
        },

        songIsTopThree(song) {
            return (this.requested_parts || []).some(
                item => item.song.pk === song.pk && item.is_top_three
            );
        },

        async toggleInTopThree(song, part) {
            const csrftoken = getCookie('csrftoken');
            let payload = {
                'song_pk': song.pk,
                'part_pk': part.pk,
            }
            const response = await fetch(this.show.request_part_api_url, {
                method: 'PATCH',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrftoken
                },
                body: JSON.stringify(payload)
            });
            const data = await response.json();

            if (!response.ok) {
                // TODO
                return;
            } else {
                this.requested_parts = data.requests;
            }
        },

        async togglePart(song, part) {
            if (this.partIsRequested(part)) {
                this.cancelRequest(song, part);
            } else {
                this.requestPart(song, part);
            }
        },

        async cancelRequest(song, part) {
            const csrftoken = getCookie('csrftoken');
            let payload = {
                'song_pk': song.pk,
                'part_pk': part.pk,
            }
            const response = await fetch(this.show.request_part_api_url, {
                method: 'DELETE',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrftoken
                },
                body: JSON.stringify(payload)
            });
            const data = await response.json();

            if (!response.ok) {
                // TODO
                return;
            } else {
                this.requested_parts = data.requests;
            }
        },

        async requestPart(song, part) {
            const csrftoken = getCookie('csrftoken');
            let payload = {
                'song_pk': song.pk,
                'part_pk': part.pk,
            }
            const response = await fetch(this.show.request_part_api_url, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrftoken
                },
                body: JSON.stringify(payload)
            });
            const data = await response.json();

            if (!response.ok) {
                // TODO
                return;
            } else {
                this.requested_parts = data.requests;
            }
        },

        async fetchRequestedParts() {
            const response = await fetch(this.show.request_part_api_url, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                },
            });
            const data = await response.json();
            this.requested_parts = data;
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
            this.fetchRequestedParts();
        },
    }));
});