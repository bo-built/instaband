document.addEventListener('alpine:init', () => {
    Alpine.data('pageApp', () => ({
        instaband_api_url: null,
        participants_api_url: null,
        invitations_api_url: null,
        instaband: [],
        participants: [],
        invitations: [],
        error_message: null,
        success_message: null,
        invitation_email: null,
        invitation_error: null,
        deleteInstabandModal: null,
        current_participant_pk: null,
        removeParticipantTarget: null,
        removeParticipantModal: null,
        edit_instaband: false,
        draft_name: null,

        toggleEditInstaband() {
            this.draft_name = clone(this.instaband.name);
            this.edit_instaband = true;
        },

        undoEditInstaband() {
            this.instaband.name = clone(this.draft_name);
            this.edit_instaband = false;
        },

        async saveInstaband() {
            const csrftoken = getCookie('csrftoken');
            const payload = {
                name: this.instaband.name,
            }
            const response = await fetch(this.instaband.api_url, {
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
                Object.assign(this.instaband, data);
                this.edit_instaband = false;
            }
        },

        async toggleAdminStatus(participant) {
            const csrftoken = getCookie('csrftoken');
            const payload = {
                is_admin: participant.is_admin,
            }
            const response = await fetch(participant.api_url, {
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
                Object.assign(participant, data);
            }
        },

        confirmRemoveParticipant(participant) {
            this.removeParticipantTarget = participant;
            this.removeParticipantModal.show();
        },

        cancelRemoveParticipant() {
            this.removeParticipantTarget = null;
            this.removeParticipantModal.hide();

        },

        async removeParticipantFromInstaband(participant) {
            const csrftoken = getCookie('csrftoken');
            const response = await fetch(participant.api_url, {
                method: 'DELETE',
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
                this.participants = this.participants.filter(
                    (p) => p.pk !== participant.pk
                );
                this.removeParticipantTarget = null;
                this.removeParticipantModal.hide();
            }
        },

        async createInvitation() {
            this.invitation_error = null;
            const csrftoken = getCookie('csrftoken');
            const response = await fetch(this.invitations_api_url, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrftoken
                },
                body: JSON.stringify({ 'user_email': this.invitation_email })
            });
            const data = await response.json();

            if (!response.ok) {
                this.invitation_error = formatResponseError(data.message);
                return;
            } else {
                this.invitations.push(data);
                this.invitation_email = null;
            }
        },

        async deleteInvitation(invitation) {
            const csrftoken = getCookie('csrftoken');
            const response = await fetch(invitation.api_url, {
                method: 'DELETE',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrftoken
                },
                body: JSON.stringify({ 'user_email': this.invitation_email })
            });
            const data = await response.json();

            if (!response.ok) {
                this.invitation_error = formatResponseError(data.message);
                return;
            } else {
                this.invitations = this.invitations.filter(i => i.pk !== invitation.pk);
            }
        },

        openDeleteInstabandModal() {
            this.deleteInstabandModal.show();
        },

        closeDeleteInstabandModal() {
            this.deleteInstabandModal.hide();
        },

        async deleteInstaband() {
            try {
                let payload = {};
                const response = await fetch(this.instaband.api_url, {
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
                    window.location.href = '/';
                }
            } catch (error) {
                console.error('Failed to delete song:', error);
            }

        },

        async fetchInstaband() {
            const response = await fetch(this.instaband_api_url, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                },
            });
            const data = await response.json();
            this.instaband = data;
        },

        async fetchParticipants() {
            const response = await fetch(this.participants_api_url, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                },
            });
            const data = await response.json();
            this.participants = data;
        },

        async fetchInvitations() {
            const response = await fetch(this.invitations_api_url, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                },
            });
            const data = await response.json();
            this.invitations = data;
        },

        async initPage(
            instaband_api_url,
            participants_api_url,
            invitations_api_url,
            current_participant_pk,
        ) {
            this.instaband_api_url = instaband_api_url;
            this.participants_api_url = participants_api_url;
            this.invitations_api_url = invitations_api_url;
            this.current_participant_pk = current_participant_pk;

            this.fetchInstaband();
            this.fetchParticipants();
            this.fetchInvitations();

            this.deleteInstabandModal = new bootstrap.Modal(this.$refs.deleteInstabandModal);
            this.$refs.deleteInstabandModal.addEventListener('hide.bs.modal', () => {
                if (document.activeElement instanceof HTMLElement) {
                    document.activeElement.blur();
                }
            });

            this.removeParticipantModal = new bootstrap.Modal(this.$refs.removeParticipantModal);
            this.$refs.removeParticipantModal.addEventListener('hide.bs.modal', () => {
                if (document.activeElement instanceof HTMLElement) {
                    document.activeElement.blur();
                }
            });
        },
    }));
});