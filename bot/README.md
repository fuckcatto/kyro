# Kyro Discord bot

Minimal replacement for the retired Pip/Formline bot, using the **same Discord application** once its owner configures the existing token securely in Daki. No message-content intent, admin commands, guild modifications, or Formline functionality.

Commands: /kyro, /collection, /community.

Run tests: `node --test index.test.mjs` (no Discord token or network required). The host requires Node.js 22+ and discord.js v14. Configure `DISCORD_TOKEN` through the hosting panel, not source code. Run `node index.mjs`.

On startup the bot replaces its application's global slash commands. Before the live cutover, retire the old entrypoint/automated redeployments, verify the application interaction routing in the official Discord developer portal, and remove any stale guild-scoped commands through normal app administration. Preserve the existing application and installation; do not delete the hosting account. Confirm the original application ID before activating this code.
