document.addEventListener('alpine:init', () => {
    Alpine.data('pageApp', () => ({
        instaband: [],
        new_show: {},
        instaband_api_url: null,
        error_message: null,
        success_message: null,
        invitation_email: null,
        invitation_error: null,

        async createInvitation() {
            this.invitation_error = null;
            const csrftoken = getCookie('csrftoken');
            const response = await fetch(this.instaband.invitations_api_url, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrftoken
                },
                body: JSON.stringify({ 'user_email': this.invitation_email })
            });
            const data = await response.json();

            if (!response.ok) {
                //console.error('Server error:', data.message);

                if (data.message && typeof data.message === 'object') {
                    this.invitation_error = Object.values(data.message).flat();
                } else if (typeof data.message === 'string') {
                    this.invitation_error = data.message;
                } else {
                    console.error('Server error:', data);
                    this.invitation_error = 'So sorry - an unknown error occurred! Try again?';
                }
                return;
            } else {
                this.instaband.invitations.push(data);
                this.invitation_email = null;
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
            this.instaband = data;
        },
    }));
});