import { test } from 'node:test';
import assert from 'node:assert/strict';
import { COMMANDS, RESPONSES, installKyro } from './index.mjs';

test('all commands are unique, Kyro-only, and have HTTPS responses', () => {
  assert.deepEqual(COMMANDS.map(x => x.name), ['kyro','collection','community']);
  assert.equal(new Set(COMMANDS.map(x => x.name)).size, COMMANDS.length);
  for (const command of COMMANDS) assert.match(RESPONSES[command.name], /^https:\/\//);
});

test('startup replaces global commands and advertises Kyro', async () => {
  const handlers = {};
  let registered, presence;
  installKyro({
    once(event, fn) { handlers[event] = fn; },
    on(event, fn) { handlers[event] = fn; },
    application: { commands: { async set(commands) { registered = commands; } } },
    user: { setPresence(value) { presence = value; } },
  });
  await handlers.clientReady();
  assert.deepEqual(registered, COMMANDS);
  assert.equal(presence.activities[0].name, 'kyro.rip');
});

test('responds privately to supported commands and ignores old commands', async () => {
  const handlers = {};
  installKyro({ once(event, fn) { handlers[event] = fn; }, on(event, fn) { handlers[event] = fn; } });
  const replies = [];
  for (const name of ['kyro', 'collection', 'community', 'pip', 'apps', 'constructor']) {
    await handlers.interactionCreate({ isChatInputCommand: () => true, commandName: name, reply: async r => replies.push(r) });
  }
  assert.deepEqual(replies.map(x => x.content), Object.values(RESPONSES));
  assert.ok(replies.every(x => x.flags === 64 && x.allowedMentions.parse.length === 0));
});
