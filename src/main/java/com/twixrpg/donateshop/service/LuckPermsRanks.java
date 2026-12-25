package com.twixrpg.donateshop.service;

import com.twixrpg.donateshop.model.DonateRank;
import com.twixrpg.donateshop.model.OwnedRank;
import net.luckperms.api.LuckPermsProvider;
import net.luckperms.api.model.PermissionHolder;
import net.luckperms.api.model.user.User;
import net.luckperms.api.node.NodeType;
import net.luckperms.api.node.types.InheritanceNode;

import java.time.Instant;
import java.util.*;

/** Isolated so the shop can still open without the optional LuckPerms plugin. */
final class LuckPermsRanks {
    static User user(UUID id) {
        try {
            return LuckPermsProvider.get().getUserManager().getUser(id);
        } catch (IllegalStateException unavailable) {
            return null;
        }
    }

    static boolean ready(UUID id) {
        return user(id) != null;
    }

    private record Path(PermissionHolder holder, long expiry) {}

    static OwnedRank current(UUID id, List<DonateRank> ranks) {
        User user = user(id);
        if (user == null) return null;
        var api = LuckPermsProvider.get();
        var contexts = api.getContextManager();
        var query = contexts.getQueryOptions(user).orElseGet(contexts::getStaticQueryOptions);
        var groups = new HashSet<String>();
        user.getInheritedGroups(query).forEach(group -> groups.add(group.getName()));
        // A chain lasts until its first expiry. Independent paths can extend it.
        Map<String, Long> until = new HashMap<>();
        var queue = new ArrayDeque<Path>();
        queue.add(new Path(user, Long.MAX_VALUE));
        while (!queue.isEmpty()) {
            var path = queue.remove();
            for (var node : path.holder().getNodes(NodeType.INHERITANCE)) {
                String group = node.getGroupName();
                if (!groups.contains(group) || !node.getValue() || node.hasExpired()
                        || !query.satisfies(node.getContexts())) continue;
                long end = node.hasExpiry() ? Math.min(path.expiry(), node.getExpiry().toEpochMilli()) : path.expiry();
                if (end <= until.getOrDefault(group, 0L)) continue;
                until.put(group, end);
                var parent = api.getGroupManager().getGroup(group);
                if (parent != null) queue.add(new Path(parent, end));
            }
        }
        return ranks.stream().filter(rank -> until.containsKey(rank.group().toLowerCase(Locale.ROOT)))
                .max(Comparator.comparingInt(DonateRank::order)).map(rank -> {
                    long end = until.get(rank.group().toLowerCase(Locale.ROOT));
                    return new OwnedRank(rank.id(), end == Long.MAX_VALUE ? OwnedRank.PERMANENT : end);
                }).orElse(null);
    }

    // Only change explicit global memberships. Never edit staff groups or world-specific grants.
    static boolean replace(UUID id, DonateRank previous, DonateRank target, long expires) {
        var user = user(id);
        if (user == null) return false;
        var api = LuckPermsProvider.get();
        if (target != null && api.getGroupManager().getGroup(target.group()) == null) return false;
        var old = user.getNodes(NodeType.INHERITANCE).stream()
                .filter(n -> n.getValue() && n.getContexts().isEmpty())
                .filter(n -> (previous != null && previous.group().equalsIgnoreCase(n.getGroupName()))
                        || (target != null && target.group().equalsIgnoreCase(n.getGroupName()))).toList();
        if (target == null && old.isEmpty()) return false;
        old.forEach(n -> user.data().remove(n));
        if (target != null) {
            var node = InheritanceNode.builder(target.group());
            if (expires != OwnedRank.PERMANENT) node.expiry(Instant.ofEpochMilli(expires));
            if (!user.data().add(node.build()).wasSuccessful()) {
                old.forEach(n -> user.data().add(n));
                return false;
            }
        }
        api.getUserManager().saveUser(user);
        return true;
    }
}
