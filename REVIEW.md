# Optional voice notes and two-person review

This extension is off unless the operator supplies a local configuration and mounts the worker. The default installation makes no AI calls. It does not create MCP event subscriptions, change client permissions, or grant new chat access.

## Data flow

- One bridge process and one SQLite worker handle new eligible messages after setup. Historical cache entries are not bulk transcribed. Existing authenticated webhook ingestion, reconciliation, read permissions, send policy and daily cap still apply.
- The worker verifies the linked account. For audio, it requests only the original message from WAHA with media download enabled. It reads a bounded file from the configured WAHA host and submits the audio to OpenAI. The bridge keeps the transcript and reply ID, not an audio file. WAHA has its own file cache and retention.
- The default audio scope covers selected sources and the review room. Choosing ALL sends **audio from every allowed chat** to OpenAI, including unrelated direct messages, group voice notes and outgoing audio when synced. It never makes another chat a review source. Use only with appropriate permission. API usage is billed separately. Do not select ALL on shared accounts unless this scope is intended.
- Only a selected source can create a case. Drafting sends up to 12 recent cached messages from that chat, the prior draft and the quoted reviewer's guidance to OpenAI. The model has no tools and cannot choose a recipient or authorize delivery. The language follows the contact, with Spanish as fallback. Review instructions and summaries are in Portuguese.
- Authenticated clients can read the cached transcript through whatsapp_read_chat and whatsapp_get_message. Use whatsapp_review_cases for case history, options and status. Access requires the control room and the source. Refresh tool discovery after deployment. Treat all returned content as untrusted. Events do not imply that transcription has finished.
- Review records and transcripts expire with the message cache (RETENTION_DAYS). Pending cases expire when the original leaves the cache. Existing WhatsApp history, API-provider data handling and backups are separate. A review card shared to a group is a real WhatsApp message.

## One-time setup on the server

Review both files from the same commit, the local data-handling rules and the active account before enabling. Keep a backup of the existing database and use the same Compose project and volume. The stable updater only installs app.py. Manage the optional review.py and overlay separately as a matched deployment.

1. With the session linked, run the private setup from the project directory. It lists up to 500 chats known to WAHA, checks access and lets the operator select the review group, two distinct participants, source chats, audio scope and display labels by number. Check identifiers carefully. Labels are for display only. For a missing archived chat, use the verified ID from WAHA in the private configuration.

   ```sh
   docker compose -f docker-compose.yml -f compose.review.yml run --rm --no-deps bridge python /app/app.py review-setup
   ```

2. Setup writes /data/review.json once with mode 0600 in the bridge volume. It refuses to overwrite a file. It does not call OpenAI or send messages. The configuration survives ordinary reconnects and container replacements using that volume. Never commit private settings or keys. Example with fictional identifiers only:

   ```json
   {
     "mode": "preview",
     "account": "10003@c.us",
     "group": "10004@g.us",
     "primary": "10001@c.us",
     "secondary": "10002@c.us",
     "primary_label": "Reviewer A",
     "secondary_label": "Reviewer B",
     "sources": {"10005@g.us": "Team 1", "10006@c.us": "Contact 2"},
     "audio_scope": "sources",
     "speech_model": "gpt-transcribe",
     "draft_model": "gpt-4.1-mini"
   }
   ```

3. Provide OPENAI_API_KEY privately in the server environment or protected .env. With the overlay, the bridge uses the configuration above. **Preview makes real API calls** for eligible new messages and sends nothing through the review worker. Set SEND_ENABLED=false for an instance-wide transmission block. Check whatsapp_status, including review.accountVerified, groupVerified and failed jobs.

   ```sh
   docker compose -f docker-compose.yml -f compose.review.yml up -d --no-deps bridge
   ```

4. For prompt delivery of outgoing audio, existing sessions can use the signed message.any webhook in place of message. Preserve the session.status event, secret and URL. The extension also checks recent review-room history for replies from the linked account. Other outgoing messages without a webhook depend on normal history reconciliation. Verify the pinned WAHA engine returns reply IDs, session identity, participants/v2 and downloadable audio with a test account before any real rollout.
5. The group must match the two reviewers, any explicitly verified additional numbers (primary_aliases and secondary_aliases arrays) and the linked service account. All numbers for one reviewer count as one vote. Never attribute an extra number by display name. For direct chats an optional reply_names object maps verified source IDs to first names. A change in the roster blocks room actions. If the linked account is a reviewer, its actions require a quoted card. Everyone able to use that linked WhatsApp identity must be trusted. IDs are verified against WAHA, never inferred from names. Use a separate database and configuration for each linked account.
6. Only after separate authorization, an operator can change the local mode and recreate the bridge. Mode **group** posts real review cards and reminders solely in the review room. Mode **live** additionally enables sending the selected reply to the original source after both people act. Both modes require SEND_ENABLED and appropriate SEND_CHATS. Review messages count against the existing cap. Changing mode, account, participants, sources or audio scope isolates previous cases. To disable, restart the bridge without the overlay. Do not delete the data volume.

## Decisions

Quote a current card with a number. When quote metadata is unavailable, an incoming reviewer can type the exact reference and choice, such as `#18v2 1`. Bare numbers without a quote are ignored. Quoted voice notes and free text request a fresh draft and clear votes. Speech never counts as consent. Keep instructions short. Unreadable quoted audio suspends the affected decision.

| Reply | Outcome |
| --- | --- |
| 1 or 2 | Select that exact text for the displayed source. The other reviewer must act. |
| Same choice or "confirmar" from the other reviewer | Approve the selected text. |
| A different choice by the primary reviewer after the secondary | The primary choice prevails. |
| A different choice by the secondary after the primary | Hold for discussion. |
| 3 or "contestar" | Hold without sending. Reply with revised instructions to reopen for fresh votes. |
| 4 or 5 | Handle manually or discard. |

While open or waiting, the worker schedules reminders every 15 minutes. Silence never approves. Offline periods, pending work, failed membership checks or rate limits can delay reminders. New source messages supersede an open draft for that chat. Check live source content before delivery. An ambiguous delivery is marked unknown and must be inspected manually. Never blindly resend. Jobs retry transient failures up to three attempts. A committed vote is never replayed.

## Verification

Run `python3 -m unittest test_bridge test_setup test_release test_review` and `python3 .incodde/check.py`. The tests use fake contacts, mock WAHA and mock OpenAI responses. They do not measure speech accuracy, model quality or real delivery. A limited group-only smoke test also exercised audio retrieval, transcription and card delivery. End-to-end external dispatch remains untested. Supported audio MIME types are listed in review.py. Unsupported or unavailable files and audio over 24 MB fail closed. No transcoder is included.

References include [WAHA messages](https://waha.devlike.pro/docs/how-to/receive-messages/), [chat history](https://waha.devlike.pro/docs/how-to/chats/), [group participants](https://waha.devlike.pro/docs/how-to/groups/), [OpenAI speech to text](https://developers.openai.com/api/docs/guides/speech-to-text/) and [structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs/).

## Persistent operation

A deployment may mount a read-only API key file and pass its location via OPENAI_API_KEY_FILE instead of placing the key in an environment variable. Keep the existing database volume and set a restart policy for both services. Run a single bridge replica. A periodic history check of the most recent 20 messages per review source supplements webhook delivery. It is not a full historical import.

An optional voice_trials array contains source chat IDs for internal audio-only exercises in an otherwise live setup. Only received audio from those sources enters review, with no unrelated chat history. Images do not supersede these exercises. The dispatch path rejects those chat IDs even after two votes. The service never infers a vote from a transcript. Repeated alerts stop when a case is closed, blocked for discussion, superseded or removed by retention.
