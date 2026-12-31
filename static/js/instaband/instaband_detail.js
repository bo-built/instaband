document.addEventListener('alpine:init', () => {
    Alpine.data('pageApp', () => ({
        instaband: [],
        upcoming_shows: [],
        new_show: {},
        instaband_api_url: null,
        post_show_api_url: null,
        show_error_message: null,
        show_success_message: null,
        instaband_loading: true,
        upcoming_shows_loading: true,

        async createShow() {
            this.show_error_message = null;
            this.show_success_message = null;
            const csrftoken = getCookie('csrftoken');
            const response = await fetch(this.post_show_api_url, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrftoken
                },
                body: JSON.stringify(this.new_show)
            });
            const data = await response.json();

            if (!response.ok) {
                this.show_error_message = formatResponseError(data.message);
                return;
            } else {
                this.show_success_message = 'You did it! You better start adding some songs now!'
                this.upcoming_shows.push(data);
                this.new_show = {};
            }
        },

        async fetchInstaband(instaband_api_url) {
            this.instaband_api_url = instaband_api_url;
            const response = await fetch(this.instaband_api_url, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                },
            });
            const data = await response.json();
            this.instaband = data;
            this.instaband_loading = false;
        },

        async fetchUpComingShows(upcoming_shows_api_url) {
            const response = await fetch(upcoming_shows_api_url, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                },
            });
            const data = await response.json();
            this.upcoming_shows = data;
            this.upcoming_shows_loading = false;
        },

        async initPage(instaband_api_url, upcoming_shows_api_url, post_show_api_url) {
            this.post_show_api_url = post_show_api_url;
            this.fetchInstaband(instaband_api_url);
            this.fetchUpComingShows(upcoming_shows_api_url);
        },
    }));
});