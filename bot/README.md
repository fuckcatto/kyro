# Kyro Discord bot

Discord-first, manually curated discovery. Same existing Discord application, no Formline functionality. No message-content intent, channel creation, moderation, automated publishing, or administrator permission needed.

## Commands
- /kyro, /collection, /community — quick links
- /search query — match a resource name or category
- /random [category] — browse a random curated resource
- /categories — category counts
- /help — command list
- /ping — gateway health

Replies are private, and resource results link to Kyro pages instead of posting external destinations. The runtime refreshes the manually maintained public catalog from the main branch at most once per five minutes, retaining the last valid snapshot if unavailable. The initial snapshot is from the catalog at build time.

## Run
Requires Node 22+ and discord.js v14. Configure the existing Discord token privately using DISCORD_TOKEN. Never publish or copy the actual token. For the existing Daki setup use `node --env-file-if-exists=.env kyro.mjs` with the contents of index.mjs saved as kyro.mjs and the existing dependencies.

`node --test index.test.mjs` runs the local tests without Discord credentials or network access.

On startup the bot replaces global slash commands. Verify the application ID, interaction endpoint and any obsolete guild-scoped commands separately using normal Discord application administration. Do not delete the Discord application or unrelated infrastructure.
