CREATE TABLE IF NOT EXISTS steam_free_pairs (pair_id TEXT PRIMARY KEY,key_hash TEXT NOT NULL,state_hash TEXT NOT NULL UNIQUE,status TEXT NOT NULL,expires INTEGER NOT NULL,user_json TEXT);
CREATE INDEX IF NOT EXISTS steam_free_pairs_expiry ON steam_free_pairs(expires);
CREATE TABLE IF NOT EXISTS steam_free_sessions (token_hash TEXT PRIMARY KEY,user_id TEXT NOT NULL,expires INTEGER NOT NULL);

CREATE TABLE IF NOT EXISTS steam_free_shares (id TEXT PRIMARY KEY,user_id TEXT NOT NULL,stats_json TEXT NOT NULL,expires INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS steam_free_shares_owner ON steam_free_shares(user_id);
