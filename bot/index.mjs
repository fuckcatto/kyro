import { pathToFileURL } from 'node:url';

export const COMMANDS = Object.freeze([
  { name: 'kyro', description: 'Open Kyro.', type: 1 },
  { name: 'collection', description: 'Browse the Kyro collection.', type: 1 },
  { name: 'community', description: 'Join the Kyro Discord community.', type: 1 },
]);

export const RESPONSES = Object.freeze({
  kyro: 'https://kyro.rip/',
  collection: 'https://kyro.rip/collection/',
  community: 'https://discord.gg/sXUpCHF6zW',
});

export function installKyro(client, readyEvent = 'clientReady') {
  if (!client || typeof client.on !== 'function') throw new TypeError('Discord client required');
  client.once(readyEvent, async () => {
    try {
      // Replace this application's global commands, rather than appending to Pip's list.
      await client.application.commands.set(COMMANDS.map(command => ({ ...command })));
      client.user.setPresence({ status: 'online', activities: [{ name: 'kyro.rip', type: 0 }] });
      console.log('[kyro] Ready; global commands replaced.');
    } catch {
      console.error('[kyro] Could not finish startup; review Discord application configuration.');
    }
  });
  client.on('interactionCreate', async interaction => {
    if (!interaction.isChatInputCommand() || !Object.hasOwn(RESPONSES, interaction.commandName)) return;
    try {
      await interaction.reply({ content: RESPONSES[interaction.commandName], allowedMentions: { parse: [] }, flags: 64 });
    } catch {
      console.error('[kyro] Command reply failed.');
    }
  });
}

async function main() {
  const token = process.env.DISCORD_TOKEN;
  if (!token) throw new Error('Configure DISCORD_TOKEN in the hosting panel.');
  const { Client, GatewayIntentBits, Events } = await import('discord.js');
  const client = new Client({ intents: [GatewayIntentBits.Guilds] });
  installKyro(client, Events.ClientReady);
  await client.login(token);
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  main().catch(() => {
    console.error('[kyro] Startup failed. Check dependency, token and Discord configuration privately.');
    process.exitCode = 1;
  });
}
