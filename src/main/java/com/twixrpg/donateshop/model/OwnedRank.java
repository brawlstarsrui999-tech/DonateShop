package com.twixrpg.donateshop.model;

/**
 * Привилегия LuckPerms или запись для напоминания об истечении.
 * expiresAtMillis: -1 — навсегда, иначе момент окончания (epoch millis).
 */
public record OwnedRank(String rankId, long expiresAtMillis) {

    public static final long PERMANENT = -1L;

    public boolean permanent() {
        return expiresAtMillis == PERMANENT;
    }

    public boolean expired(long now) {
        return !permanent() && expiresAtMillis <= now;
    }
}
