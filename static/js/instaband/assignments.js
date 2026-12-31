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
                return 'bg-dark';
            }
            if (this.selected_role && part.pk !== this.selected_role.pk) {
                return 'bg-light text-dark';
            }
            if (part.participant) {
                return 'bg-success text-dark';
            }
            if (this.show.initial_assigment_lock && !part.participant) {
                return 'bg-danger';
            }
            return 'bg-warning text-dark';
        },

        requestCellClass(participant, song, requested_part) {
            const SUCCESS = 'alert alert-success';
            const INFO = 'alert alert-info';
            const WARNING = 'alert alert-warning';
            const DANGER = 'alert alert-danger';
            const DISABLED = 'alert text-body-tertiary';

            const part = requested_part?.part;
            const role = this.selected_role;
            const assignedPk = part?.participant?.pk;
            const assignedToThem = !!part && assignedPk === participant.pk;
            const assignedToOther = assignedPk != null && assignedPk !== participant.pk;

            // 1) No role selected
            if (!role) {
                if (!part) return '';
                if (assignedToThem) return SUCCESS;       // 1a
                if (assignedToOther) return DISABLED;     // 1b
                return this.show.initial_assigment_lock
                    ? DANGER                              // locked and unassigned
                    : INFO;                               // 1c
            }

            // 2) Role selected
            if (!part) return DISABLED;                   // 2e

            if (song.pk === this.selected_song?.pk) {
                if (part.pk !== role.pk) return DISABLED; // 2c
                return assignedToThem ? SUCCESS : INFO;   // 2a, 2b
            }

            const requestedRole = role.requests?.some(
                request => request.participant?.pk === participant.pk
            );

            return assignedToThem && requestedRole
                ? WARNING                                 // 2d
                : DISABLED;                               // 2e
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