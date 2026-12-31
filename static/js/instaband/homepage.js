document.addEventListener('alpine:init', () => {
    Alpine.data('pageApp', () => ({
        instabands: [],
        new_instaband: {},
        instaband_api_url: null,
        error_message: null,
        success_message: null,
        invitation_list_api: null,
        invitations: [],
        bands_loading: true,

        async acceptInvitation(invitation) {
            const csrftoken = getCookie('csrftoken');
            const response = await fetch(invitation.accept_api, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrftoken
                },
                body: JSON.stringify(this.new_instaband)
            });
            const data = await response.json();

            if (response.ok) {
                await this.getUpcomingShows(data.instaband);
                this.instabands.push(data.instaband);
                this.invitations = this.invitations.filter(i => i.pk !== invitation.pk);
            } else {
                alert('oops');
            }
        },

        async declineInvitation(invitation) {
            const csrftoken = getCookie('csrftoken');
            const response = await fetch(invitation.decline_api, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrftoken
                },
                body: JSON.stringify(this.new_instaband)
            });
            const data = await response.json();

            if (response.ok) {
                this.invitations = this.invitations.filter(i => i.pk !== invitation.pk);
            } else {
                alert('oops');
            }
        },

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

        async getUpcomingShows(instaband) {
            const response = await fetch(instaband.upcoming_shows_url, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                },
            });
            const data = await response.json();
            instaband.upcoming_shows = data;
        },

        async getInstabands() {
            try {
                const response = await fetch(this.instaband_api_url);
                if (!response.ok) throw new Error(`Request failed: ${response.status}`);
                this.instabands = await response.json();

                await Promise.all(
                    this.instabands.map(instaband => this.getUpcomingShows(instaband))
                );
            } catch (error) {
                console.error(error);
                this.error_message = 'Could not load your ShuffleBands.';
            } finally {
                this.bands_loading = false;
            }
        },

        async getInvitations() {
            const invitations_response = await fetch(this.invitation_list_api, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                },
            });
            const invitations_data = await invitations_response.json();
            this.invitations = invitations_data;

        },

        async initPage(instaband_api_url, invitation_list_api) {
            this.instaband_api_url = instaband_api_url;
            this.getInstabands();

            this.invitation_list_api = invitation_list_api;
            this.getInvitations();
        },
    }));
});