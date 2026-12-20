document.addEventListener('alpine:init', () => {
    Alpine.data('pageApp', () => ({
        instabands: [],
        new_instaband: {},
        instaband_api_url: null,
        error_message: null,
        success_message: null,

        async createInstaband() {
            this.error_message = null;
            this.success_message = null;
            const csrftoken = getCookie('csrftoken');
            const response = await fetch(this.instaband_api_url, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrftoken
                },
                body: JSON.stringify(this.new_instaband)
            });
            const data = await response.json();

            if (!response.ok) {
                //console.error('Server error:', data.message);

                if (data.message && typeof data.message === 'object') {
                    this.error_message = Object.values(data.message).flat();
                } else if (typeof data.message === 'string') {
                    this.error_message = data.message;
                } else {
                    console.error('Server error:', data);
                    this.error_message = 'So sorry - an unknown error occurred! Try again?';
                }
                return;
            } else {
                this.success_message = 'You did it! You better start scheduling some shows now!'
                this.instabands.push(data);
            }
        },

        async initPage(instaband_api_url) {
            this.instaband_api_url = instaband_api_url;
            const response = await fetch(this.instaband_api_url, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                },
            });
            const data = await response.json();
            this.instabands = data;
        },
    }));
});