document.addEventListener('alpine:init', () => {
    Alpine.data('pageApp', () => ({
        show_api_url: null,
        song_api_url: null,
        show_participants_url: null,
        draft_api_url: null,
        show: {},
        songs: [],
        draft_error_message: null,
        participants: {},
        assignments_loading: false,
        show_loading: true,
        songs_loading: true,
        participants_loading: true,
        selected_role: null,
        selected_song: null,

        setAllLoading() {
            this.selected_role = null;
            this.selected_song = null;
            this.participants_loading = true;
            this.show_loading = true;
            this.assignments_loading = true;
        },

        async toggleLock(phase) {
            const csrftoken = getCookie('csrftoken');

            const response = await fetch(this.show.show_lock_api, {
                method: 'PATCH',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrftoken
                },
                body: JSON.stringify({ 'lock': phase })
            });
            const data = await response.json();

            if (!response.ok) {
                this.draft_error_message = formatResponseError(data.message);
                return;
            } else {

                this.show = data;
            }
        },

        async generateUnfilled() {
            const csrftoken = getCookie('csrftoken');
            const response = await fetch(this.show.show_draft_api + '?phase=fill-in', {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrftoken
                },
                body: JSON.stringify({})
            });
            const data = await response.json();

            if (!response.ok) {
                this.draft_error_message = formatResponseError(data.message);
                return;
            } else {

                await Promise.all([
                    this.fetchSongs(),
                ]);
                this.assignments_loading = false;
            }
        },

        async generateAutoDraft() {
            this.setAllLoading();
            const csrftoken = getCookie('csrftoken');
            const response = await fetch(this.show.show_draft_api, {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrftoken
                },
                body: JSON.stringify({})
            });
            const data = await response.json();

            if (!response.ok) {
                this.draft_error_message = formatResponseError(data.message);
                return;
            } else {

                await Promise.all([
                    this.fetchShow(),
                    this.fetchSongs(),
                    this.fetchParticipants()
                ]);
                this.assignments_loading = false;
            }
        },

        async clearDraft() {
            this.setAllLoading();
            const csrftoken = getCookie('csrftoken');
            const response = await fetch(this.show.show_draft_api, {
                method: 'DELETE',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrftoken
                },
                body: JSON.stringify({})
            });
            const data = await response.json();

            if (!response.ok) {
                this.draft_error_message = formatResponseError(data.message);
                return;
            } else {
                await Promise.all([
                    this.fetchShow(),
                    this.fetchSongs(),
                    this.fetchParticipants()
                ]);
                this.assignments_loading = false;
            }
        },

        async assignRole(song, part, participant) {
            if (part.is_locked) {
                safe_to_proceed = false;
            } else {
                safe_to_proceed = true;
            }
            if (safe_to_proceed) {
                const csrftoken = getCookie('csrftoken');
                if (part.participant && part.participant.pk == participant.pk) {
                    payload_participant = null;
                } else {
                    payload_participant = participant.pk;
                }

                let payload = {
                    'song_pk': song.pk,
                    'part_pk': part.pk,
                    'assignee_pk': payload_participant,
                    'is_locked': !part.is_locked,
                }

                const response = await fetch(part.assign_part_api, {
                    method: 'PATCH',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': csrftoken
                    },
                    body: JSON.stringify(payload)
                });
                const data = await response.json();

                if (!response.ok) {
                    this.draft_error_message = formatResponseError(data.message);
                    alert(data.message);
                    return;
                } else {
                    if (part.participant?.pk == participant.pk) {
                        Object.assign(part, data);
                    } else {
                        Object.assign(part, data);
                        this.selected_role = null;
                        this.selected_song = null;
                    }
                }
            }
        },

        async toggleLockedPart(part) {
            const csrftoken = getCookie('csrftoken');
            const response = await fetch(part.lock_part_api, {
                method: 'PATCH',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrftoken
                },
                body: JSON.stringify({})
            });
            const data = await response.json();

            if (!response.ok) {
                this.draft_error_message = formatResponseError(data.message);
                alert(data.message);
                return;
            } else {
                part.is_locked = !part.is_locked;
            }
        },

        getSongRequests(participant, song) {
            if (!song?.parts || !participant) return null;

            for (const part of song.parts) {
                const matchedRequest = part.requests?.find(
                    request => request?.participant?.pk === participant.pk
                );

                if (matchedRequest) {
                    return {
                        part: part,
                        is_top_three: matchedRequest.is_top_three
                    };
                }
            }

            return null;
        },

        async fetchParticipants() {
            this.participants_loading = true;
            const response = await fetch(this.show_participants_url, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                },
            });
            const data = await response.json();
            this.participants = data;
            this.participants_loading = false;
        },

        async fetchSongs() {
            this.songs_loading = true;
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

        async fetchShow() {
            this.show_loading = true;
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

        dataLoading() {
            return this.assignments_loading || this.show_loading || this.participants_loading || this.songs_loading;
        },

        participantPartCount(participant) {
            let partCount = 0;
            this.songs.forEach(song => {
                song.parts.forEach(part => {
                    if (part.participant?.pk == participant.pk) {
                        partCount++;
                    }
                });
            });
            return partCount;
        },

        partClass(part) {
            if (this.selected_role && part.pk === this.selected_role.pk) {
                return '';
            }
            if (this.selected_role && part.pk !== this.selected_role.pk) {
                return 'text-body-tertiary';
            }
            if (part.participant) {
                return 'text-success';
            }
            if (this.show.initial_assigment_lock && !part.participant) {
                return 'text-danger';
            }
            return '';
        },

        requestCellClass(participant, song, requested_part, is_assigned) {

            const cellPart = requested_part?.part;

            const partIsLocked = this.show.initial_assigment_lock &&
                cellPart?.participant?.pk !== participant?.pk;

            const partNeedsSecondPhaseAssignment = this.show.initial_assigment_lock &&
                !cellPart?.participant;

            if (partNeedsSecondPhaseAssignment) {
                return 'text-danger';
            }

            if (partIsLocked) {
                return 'text-body-tertiary';
            }

            if (!this.selected_role) {
                if (is_assigned) {
                    return 'text-success';
                }

                return cellPart?.participant ? 'text-body-tertiary' : '';
            }

            const isSelectedRole = cellPart?.pk === this.selected_role.pk;
            const isOtherSong = song?.pk !== this.selected_song?.pk;
            const requestedSelectedRole = this.selected_role.requests?.some(
                req => req.participant?.pk === participant?.pk
            );

            if (isSelectedRole) {
                return is_assigned ? 'text-success fw-bold' : 'text-info fw-bold';
            }

            if (isOtherSong && requestedSelectedRole && cellPart?.participant && is_assigned) {
                return 'text-warning fw-bold';
            }

            return 'text-body-tertiary';
        },

        async initPage(show_api_url, song_api_url, show_participants_url) {
            this.show_api_url = show_api_url;
            this.song_api_url = song_api_url;
            this.show_participants_url = show_participants_url;

            this.fetchShow();
            this.fetchSongs();
            this.fetchParticipants();

        },
    }));
});