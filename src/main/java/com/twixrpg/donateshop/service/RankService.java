package com.twixrpg.donateshop.service;

import com.twixrpg.donateshop.DonateShopPlugin;
import com.twixrpg.donateshop.model.DonateRank;
import com.twixrpg.donateshop.model.DurationOption;
import com.twixrpg.donateshop.model.OwnedRank;
import com.twixrpg.donateshop.model.Quote;
import org.bukkit.Bukkit;
import org.bukkit.entity.Player;

import java.time.Instant;
import java.time.ZoneId;
import java.time.format.DateTimeFormatter;
import java.util.UUID;

public final class RankService {

    private static final DateTimeFormatter DATE_FORMAT =
            DateTimeFormatter.ofPattern("dd.MM.yyyy HH:mm").withZone(ZoneId.systemDefault());

    private final DonateShopPlugin plugin;
    private final PlayerDataStore store;

    public RankService(DonateShopPlugin plugin, PlayerDataStore store) {
        this.plugin = plugin;
        this.store = store;
    }

    public boolean luckPermsAvailable() {
        return Bukkit.getPluginManager().isPluginEnabled("LuckPerms");
    }

    public boolean ready(UUID uuid) {
        return luckPermsAvailable() && LuckPermsRanks.ready(uuid);
    }

    public OwnedRank activeOwned(UUID uuid) {
        return ready(uuid) ? LuckPermsRanks.current(uuid, plugin.config().ranks()) : null;
    }

    /**
     * Правила покупки:
     *  - нет привилегии: любая привилегия на любой срок по обычной цене срока;
     *  - вечная привилегия: старшую можно только докупить навсегда за разницу цен,
     *    свою/младшую купить нельзя, сроки недоступны;
     *  - временная привилегия: свою можно продлить (тот же срок прибавляется) или
     *    выкупить навсегда за полную цену; старшую временную — купить заново
     *    (срок считается с момента покупки), младшую — нельзя, пока активна старшая.
     */
    public Quote quote(Player player, DonateRank target, DurationOption duration) {
        if (!ready(player.getUniqueId())) return Quote.deny("Данные LuckPerms пока недоступны.");
        OwnedRank owned = activeOwned(player.getUniqueId());
        if (owned == null) {
            return Quote.allow(plugin.config().priceFor(target, duration), "NEW");
        }
        DonateRank current = plugin.config().rank(owned.rankId());
        if (current == null) { // привилегия удалена из конфига — считаем, что её нет
            return Quote.allow(plugin.config().priceFor(target, duration), "NEW");
        }

        if (owned.permanent()) {
            if (target.order() <= current.order()) {
                return Quote.deny("У вас уже есть вечная привилегия " + plainName(current)
                        + (target.order() == current.order() ? "." : " — она выше выбранной."));
            }
            if (!duration.permanent()) {
                return Quote.deny("У вас вечная привилегия " + plainName(current)
                        + ": доступен только апгрейд навсегда.");
            }
            return Quote.allow(target.price() - current.price(), "UPGRADE");
        }

        // временная привилегия
        if (target.order() < current.order()) {
            return Quote.deny("Пока активна привилегия " + plainName(current)
                    + ", купить младшую нельзя.");
        }
        if (duration.permanent()) {
            return Quote.allow(target.price(),
                    target.id().equals(current.id()) ? "CONVERT" : "REPLACE");
        }
        return Quote.allow(plugin.config().priceFor(target, duration),
                target.id().equals(current.id()) ? "EXTEND" : "REPLACE");
    }

    /**
     * Выдать привилегию и записать срок. Вызывать только ПОСЛЕ успешного списания TwixCoin.
     * При отказе LuckPerms возвращает false — вызывающий код возвращает деньги.
     */
    public boolean grant(Player player, DonateRank rank, DurationOption duration, Quote quote) {
        if (!luckPermsAvailable()) return false;
        OwnedRank previous = activeOwned(player.getUniqueId());
        DonateRank previousRank = previous == null ? null : plugin.config().rank(previous.rankId());


        long now = System.currentTimeMillis();
        long expires;
        if (duration.permanent()) {
            expires = OwnedRank.PERMANENT;
        } else if ("EXTEND".equals(quote.action()) && previous != null) {
            expires = Math.max(now, previous.expiresAtMillis()) + duration.days() * 86_400_000L;
        } else {
            expires = now + duration.days() * 86_400_000L;
        }

        if (!LuckPermsRanks.replace(player.getUniqueId(), previousRank, rank, expires)) return false;
        store.set(player.getUniqueId(), new OwnedRank(rank.id(), expires));
        return true;
    }

    /** Административная выдача без оплаты. days <= 0 — навсегда. */
    public boolean adminSet(Player target, DonateRank rank, int days) {
        DurationOption duration = days <= 0
                ? plugin.config().permanentDuration()
                : new DurationOption("admin", days, 100, org.bukkit.Material.CLOCK, days + " дн.");
        if (duration == null) return false;
        // с точки зрения grant это обычная новая выдача/замена
        OwnedRank previous = activeOwned(target.getUniqueId());
        Quote fake = Quote.allow(0, previous != null && previous.rankId().equals(rank.id()) && days > 0 ? "EXTEND" : "NEW");
        return grant(target, rank, duration, fake);
    }

    /** Снять привилегию полностью (группу LuckPerms + запись). */
    public boolean removeRank(Player target) {
        UUID id = target.getUniqueId();
        OwnedRank owned = activeOwned(id);
        if (owned == null || !LuckPermsRanks.replace(id, plugin.config().rank(owned.rankId()), null, 0)) return false;
        store.remove(id);
        return true;
    }

    /** Local receipts are only reminders. LuckPerms manages all expirations. */
    public void checkExpiry(Player player) {
        UUID id = player.getUniqueId();
        OwnedRank receipt = store.get(id);
        if (receipt == null || !receipt.expired(System.currentTimeMillis()) || !ready(id)) return;
        store.remove(id);
        DonateRank rank = plugin.config().rank(receipt.rankId());
        if (rank != null && activeOwned(id) == null) {
            player.sendMessage(com.twixrpg.donateshop.Text.mm(plugin.config().msg("rank-expired",
                    "rank", rank.displayName())));
        }
    }

    public static String formatDate(long epochMillis) {
        return DATE_FORMAT.format(Instant.ofEpochMilli(epochMillis));
    }

    public static String plainName(DonateRank rank) {
        if (rank == null) return "?";
        String stripped = rank.displayName() == null ? "" : rank.displayName().replaceAll("<[^>]+>", "").trim();
        return stripped.isEmpty() ? rank.id() : stripped;
    }

    /** Текст срока для сообщений: "навсегда" / "7 дн." / "до 01.01.2027 12:00". */
    public String durationText(OwnedRank owned) {
        if (owned == null) return "нет";
        if (owned.permanent()) return "навсегда";
        return "до " + formatDate(owned.expiresAtMillis());
    }
}
